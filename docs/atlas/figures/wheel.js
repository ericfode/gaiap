{
  const { G } = globalThis
  const { h, cr, num, clamp, range, sum, lantern: L } = G

  const { opening, laps } = L.wallet
  const climb = (from, steps) => steps.reduce((all, step) => [...all, all.at(-1) + step], [from])
  const wallet = climb(opening, laps), today = wallet.at(-1), grew = today - opening
  const job = id => L.jobs.find(job => job.id === id)

  const booked = one => {
    const earned = sum(one.trade)
    return { ...one, earned, borrowed: grew - earned, left: opening + earned, mondays: climb(opening, one.trade) }
  }
  L.wheel = {
    wallet,
    shares: laps.map((lap, i) => lap / wallet[i]),
    factions: [
      { id: 'lantern', name: L.name, tone: 'trade', trade: laps },
      { id: 'owners', name: 'Owners pay in', tone: 'fund', trade: [-200000, -260000, -310000, -390000, -440000, -520000] },
      { id: 'shelves', name: 'Shelves run empty', tone: 'goods', trade: [-140000, -190000, -240000, -270000, -330000, -380000], stock: 15000000 },
      { id: 'bills', name: 'Bills pile up', tone: 'soft', trade: [-80000, -130000, -190000, -210000, -260000, -310000] },
    ].map(booked),
    next: climb(L.result, [-sum(L.close, id => job(id).net), ...L.room.map(room => room.ships * room.each)]),
  }
  const { factions, shares, next } = L.wheel
  const [lantern, owners, shelves, bills] = factions
  const shelved = shelves.stock - shelves.borrowed, most = next.at(-1)

  const ease = t => t * t * (3 - 2 * t)
  const settle = t => 1 - (1 - t) ** 3
  const flat = t => t
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const whole = (centi, sign = false) => num(centi / 100, { sign })
  const percent = share => `${(share * 100).toFixed(1)}%`

  const during = (mondays, t) => {
    const i = clamp(Math.floor(t), 0, mondays.length - 2)
    return lerp(mondays[i], mondays[i + 1], t - i)
  }
  const full = t => during(wallet, t)
  const spot = (c, value, t) => [c.x + Math.sin(t * 2 * Math.PI) * value * c.k, c.y - Math.cos(t * 2 * Math.PI) * value * c.k]
  const curl = (c, value, from, to) => {
    const n = Math.max(1, Math.ceil(Math.abs(to - from) * 12)), third = (to - from) / n / 3
    const knots = range(n + 1).map(i => {
      const t = lerp(from, to, i / n), [x, y] = spot(c, value(t), t), rise = (value(t + 1e-3) - value(t - 1e-3)) / 2e-3 * c.k
      const [sin, cos, round] = [Math.sin(t * 2 * Math.PI), Math.cos(t * 2 * Math.PI), value(t) * c.k * 2 * Math.PI]
      return { x, y, dx: (cos * round + sin * rise) * third, dy: (sin * round - cos * rise) * third }
    })
    const at = (x, y) => `${x.toFixed(2)} ${y.toFixed(2)}`
    return at(knots[0].x, knots[0].y) + range(n).map(i => {
      const [a, b] = [knots[i], knots[i + 1]]
      return `C${at(a.x + a.dx, a.y + a.dy)} ${at(b.x - b.dx, b.y - b.dy)} ${at(b.x, b.y)}`
    }).join('')
  }
  const line = (c, value, from, to) => `M${curl(c, value, from, to)}`
  const band = (c, outer, inner, from, to) => `M${curl(c, outer, from, to)}L${curl(c, inner, to, from)}Z`

  const side = { left: full(5.75) / today, right: full(5.25) / today, down: full(5.5) / today }
  const swing = { left: today + most * 0.75, right: today + most * 0.25, down: today + most * 0.5, up: today + most }

  const plan = v => {
    const tall = v.w < 640, across = side.left + side.right, columns = tall ? 2 : 4
    const r = tall ? Math.min(106, (v.w - 12) / 2 / across) : Math.min(140, (v.w - (v.wide ? 96 : 48)) / 4 / across)
    const high = r * (1 + side.down), under = tall ? 84 : 66, broad = r * across
    const pitch = Math.min((v.w - broad) / (columns - 1), broad + 72), left = (v.w - broad - pitch * (columns - 1)) / 2
    const room = tall ? (high + under) * 2 + 16 : v.wide ? 456 : 372, top = tall ? 36 : (room - high - under) / 2 + 22
    const k = Math.min((v.w - 16) / (swing.left + swing.right), (room - (tall ? 100 : 28)) / (swing.up + swing.down))
    const x = tall ? (v.w + (swing.left - swing.right) * k) / 2 : v.w * 0.41
    return {
      tall, r, small: r < 110, w: v.w, h: room, pitch, title: v.wide ? 18 : 15, note: v.wide ? 16 : 14,
      seat: i => ({ x: left + r * side.left + i % columns * pitch, y: top + r + Math.floor(i / columns) * (high + under), k: r / today }),
      front: { x, y: room - swing.down * k - 4, k },
    }
  }

  const place = (p, i, s) => {
    const home = p.seat(i), t = i ? 0 : ease(part(s.step, 2.1, 2.42))
    return { x: lerp(home.x, p.front.x, t), y: lerp(home.y, p.front.y, t), k: lerp(home.k, p.front.k, t) }
  }
  const returned = (i, s) => i ? settle(part(s.step, 0.9 + i * 0.14, 1.52 + i * 0.14)) : 0

  const train = (c, value, t, o) => {
    const [x, y] = spot(c, value, t)
    return G.train({ at: () => ({ x, y, angle: t % 1 * 360 }) }, 1, { tone: 'ink', long: 22, high: 12, ...o })
  }

  const tips = {
    lantern: `Trade earned all of it, and each lap added a larger share than the one before: ${G.list(shares.map(percent))}.`,
    owners: `Its owners paid in ${whole(owners.borrowed)}, and trade lost ${whole(-owners.earned)}. Without its owners this wheel runs backward.`,
    shelves: `It sold ${whole(shelves.borrowed)} of goods and bought none back. ${whole(shelved)} is left. At this week’s pace that is gone on Tuesday, an estimate.`,
    bills: `It owes ${whole(bills.borrowed)}. If it paid today, ${whole(bills.left)} would be left.`,
  }

  const wheel = (p, one, i, s) => {
    const c = place(p, i, s), gone = returned(i, s), { run } = s, flood = Math.min(run, 6 * ease(part(s.step, 0.04, 0.96)))
    const own = t => during(one.mondays, t), rim = t => lerp(full(t), own(t), gone), start = () => opening
    const from = Math.max(0, flood - 1), look = one.tone === 'goods' ? { fill: 'goods', line: 'goods-edge', size: 1.5 } : { fill: one.tone }
    const r0 = opening * c.k, away = 1 - part(s.step, 0, 0.3)
    return G.group([
      G.dot(c.x, c.y, r0, { fill: 'zone' }),
      gone > 0 && G.shape(band(c, start, own, from, flood), { fill: 'short' }),
      flood > 0 && gone < 1 && G.shape(i ? band(c, rim, own, from, flood) : band(c, own, start, from, flood), look),
      flood < run && G.shape(line(c, rim, flood, run), { line: 'ink', size: 2.5, cap: 'butt' }),
      from > 0 && G.shape(line(c, rim, 0, from), { line: 'ground', size: 2, cap: 'butt', fade: 1 - gone }),
      G.dot(c.x, c.y, r0, { fill: 'none', line: 'ink', size: 1 + flood / 6 }),
      G.rule(c.x, c.y - r0, c.x, c.y - lerp(full(run), opening, gone) * c.k - 17, { tone: 'ink', size: 1.5 }),
      away > 0 && train(c, full(run), run, { fade: away, ...p.small && { long: 18, high: 10 } }),
      G.text(c.x, c.y, whole(lerp(full(run), own(run), gone)), { size: Math.round(r0 * 0.38), weight: 800, at: 'middle', mid: true, fade: 1 - part(s.step, 2.3, 2.42) }),
    ], { fade: i ? 1 - part(s.step, 2, 2.2) : 1, k: `wheel-${one.id}`, tip: s.step >= 1 && tips[one.id] })
  }

  const lesson = (p, s, v) => {
    const c = p.seat(0), fade = 1 - part(s.step, 1, 1.2), size = p.note
    if (fade <= 0 || G.bare) return null
    const text = p.small ? 'one week' : 'one lap is one week', begin = p.small ? 0.03 : 0.02
    const path = t => full(5 + t) + 8 / c.k, end = begin + (G.width(text, size, 600) + 8) / (2 * Math.PI * path(0.1) * c.k)
    const [x, y] = spot(c, path(end) + 5 / c.k, end)
    return G.group([
      G.text(c.x, c.y - full(s.run) * c.k - 23, s.run < 5.9 ? `week ${Math.floor(s.run) + 1}` : 'Monday', { size, weight: 600, at: 'middle' }),
      G.group([
        h`<path id="${v.id}-track" d="${line(c, path, begin, 0.4)}" fill="none"/>`,
        h`<text font-size="${size}" font-weight="600" fill="var(--ink)" data-halo stroke="var(--ground)" stroke-width="3" paint-order="stroke"><textPath href="#${v.id}-track">${text}</textPath></text>`,
        h`<path d="M0 -4.5L11 0L0 4.5L3 0Z" transform="translate(${x} ${y}) rotate(${end * 360})" fill="var(--ink)"/>`,
      ], { fade: part(s.run, 5.7, 6) }),
    ], { fade, k: 'lesson' })
  }

  const others = ['Second faction', 'Third faction', 'Fourth faction']
  const came = {
    lantern: [`${whole(lantern.earned)} earned in trade`, `${whole(lantern.earned)} earned`],
    owners: [`${whole(owners.borrowed)} from its owners`, `${whole(owners.borrowed)} from owners`, `${whole(owners.borrowed)} paid in`],
    shelves: [`${whole(shelves.borrowed)} sold off, ${whole(shelved)} left`, `${whole(shelves.borrowed)} sold off`],
    bills: [`${whole(bills.borrowed)} not paid yet`, `${whole(bills.borrowed)} unpaid`],
  }

  const alone = one => `trade alone ${one.earned < 0 ? 'lost' : 'made'} ${whole(Math.abs(one.earned))}`

  const words = (p, one, i, s) => {
    const { x, y } = p.seat(i), at = y + p.r * side.down + 32, away = 1 - part(s.step, 2, 2.14)
    const shown = n => Math.max(0, 1 - Math.abs(s.step - n) * 2.6) * away
    const say = (text, down, o) => G.text(x, at + down, text, { size: p.note, weight: 600, at: 'middle', room: Math.min(p.pitch - 12, 2 * x, 2 * (p.w - x)), ...o })
    const title = { size: p.title, weight: 800 }, cramped = G.width(alone(lantern), p.note, 600) > p.pitch - 12
    return [
      i > 0 && say(others[i - 1], 0, { ...title, fade: shown(0) }),
      say(one.name, 0, { ...title, fade: i ? (s.step > 1 ? away : shown(1)) : away }),
      say(came[one.id], p.note + 8, { fade: shown(1) }),
      say(cramped ? alone(one).replace(' alone', '') : alone(one), p.note + 8, { fade: shown(2), tone: one.earned < 0 ? 'short' : 'ink' }),
    ]
  }

  const began = (p, s) => {
    const fade = part(s.step, 1.8, 1.98) * (1 - part(s.step, 2, 2.15)), c = p.seat(1)
    return fade > 0 && G.text(c.x, c.y - opening * c.k - 23, `start ${whole(opening)}`, { size: p.note, weight: 600, at: 'middle', fade })
  }

  const ride = s => ease(part(s.step, 2.38, 2.96))
  const same = climb(opening, [...laps, L.result])
  const ahead = s => t => during([...wallet, today + s.lap], t)
  const lap = (p, s) => {
    const to = 6 + ride(s), c = place(p, 0, s), now = t => during(same, t), then = ahead(s), more = s.lap > L.result
    return to > 6 && G.group([
      G.shape(band(c, now, t => during(same, t - 1), 6, to), { fill: 'trade', fade: 0.3 }),
      more && G.shape(band(c, then, now, 6, to), { fill: 'build', fade: 0.2 }),
      G.shape(line(c, now, 6, to), { line: 'trade', size: 2, cap: 'butt' }),
      more && G.shape(line(c, then, 6, to), { line: 'build', size: 2.5, cap: 'butt' }),
      G.rule(c.x, c.y - today * c.k, c.x, c.y - lerp(today, then(7), ride(s)) * c.k, { tone: 'ink', size: 1.5 }),
    ], { k: 'ahead' })
  }
  const rider = (p, s) => {
    const t = ride(s)
    return t < 1 && s.step > 2.3 && train(place(p, 0, s), ahead(s)(6 + t), t, { fade: part(s.step, 2.3, 2.38), k: 'rider' })
  }

  const notch = value => next.reduce((best, one, i) => Math.abs(one - value) < Math.abs(next[best] - value) ? i : best, 0)
  const choose = ({ lap }, by) => ({ lap: next[clamp(Math.round(notch(lap) + by), 0, next.length - 1)] })
  const handle = (p, { step, lap }) => {
    const { x, y, k } = p.front, high = value => y - (today + value) * k
    return step === 3 && [
      G.rule(x, high(lap), x, high(most), { tone: 'soft', size: 1.5 }),
      next.map(value => G.dot(x, high(value), 3.5, { fill: value > lap ? 'soft' : 'ink' })),
      G.knob(x, high(lap), { r: 15, way: 'v', grab: 'lap', label: 'How much of the plan', said: `${rungs[notch(lap)].did}, ${cr(G.snap(lap, 100))}`, now: notch(lap), low: 0, high: next.length - 1 }),
    ]
  }

  const closed = G.list(L.close.map(id => job(id).name)), [first, second] = L.room
  const rungs = [
    { did: 'nothing changed', word: 'Same again', say: `Change nothing and the wheel turns on at the same pace. Another week like this one would add ${whole(L.result)}, projected.` },
    { did: `${G.word(L.close.length)} jobs closed`, word: 'Cut losses', say: `Close ${closed}. One lap would add nearly as much as the last six together, projected.` },
    { did: `${G.word(L.close.length)} jobs closed and ${first.ships}\u00a0ships moved`, word: 'Push now', say: `Close ${closed} and send ${first.ships} ships to ${job(first.job).name}. One lap would beat the last six together, projected.` },
    { did: 'the whole plan', word: 'Push now', say: `Close ${closed} and send ${first.ships + second.ships} ships to where buyers wait. One lap would beat the last six together, projected.` },
  ]

  const worth = (p, s, v) => {
    const fade = part(s.step, 2.42, 2.6), c = p.front, size = p.tall ? 40 : v.wide ? 60 : 44
    if (fade <= 0) return null
    const x = p.tall ? 0 : c.x + 30, y = p.tall ? size * 0.7 + 18 : 14 + size * 0.7, at = notch(s.lap), hub = Math.round(opening * c.k * 0.36)
    const again = `${whole(L.result, true)} ${p.tall ? 'same again' : 'another week like this one'}, projected`, room = v.w - c.x - (p.tall ? 10 : 30)
    const lift = (G.wrap(again, room, p.note, 600).length - 1) * p.note * 1.25
    return G.group([
      G.text(x - size * 0.05, y, cr(G.snap(s.lap * ride(s), 100), { sign: true }), { size, weight: 800, tone: at ? 'build' : 'ink' }),
      G.text(x, y + 25, [`one lap with ${rungs[at].did}, projected`, `${rungs[at].did}, projected`], { size: v.wide ? 18 : 15, weight: 600, ...p.tall ? { wrap: 280 } : { room: v.w - x } }),
      at > 0 && G.text(p.tall ? c.x + 10 : x, c.y - (today + L.result) * c.k + (p.tall ? 11 : 14) - lift, again, { size: p.note, weight: 600, wrap: room }),
      G.text(c.x, c.y - hub * 0.42, 'six laps', { size: p.note, weight: 600, at: 'middle' }),
      G.text(c.x, c.y + hub * 0.62, whole(grew, true), { size: hub, weight: 800, at: 'middle' }),
    ], { fade, k: 'worth' })
  }

  const scenes = [
    () => ({
      say: `One lap is one week, and further out is more money. In six weeks each wallet went from ${whole(opening)} to ${whole(today)}.`,
      sign: { state: 'unknown', word: 'Healthy?', figure: cr(G.snap(grew, 100), { sign: true }), note: 'All four grew by this. The wallet cannot say how.' },
    }),
    () => ({
      say: `Only ${L.name} earned all of its growth. The rest came from owners, from goods sold and never replaced, and from bills left unpaid.`,
      sign: { state: 'short', word: 'Borrowed', figure: `${factions.filter(one => one.borrowed).length} of ${factions.length}`, note: `Only ${L.name} earned its growth. The rest goes back.` },
    }),
    () => ({
      say: `Pay back the owners, refill the shelves and pay the bills, and three wheels shrink below their start. ${L.name}’s keeps its size.`,
      sign: { state: 'grown', word: 'Turns by itself', figure: `+${percent(shares.at(-1))}`, note: `Trade added ${whole(laps.at(-1))} to ${whole(wallet.at(-2))}, its biggest lap yet.` },
    }),
    s => ({
      say: rungs[notch(s.lap)].say,
      sign: { state: notch(s.lap) ? 'funded' : 'holds', word: rungs[notch(s.lap)].word, figure: cr(G.snap(s.lap, 100)), note: `Projected, one lap. ${s.lap === L.result ? 'The same amount as this week.' : `${(s.lap / L.result).toFixed(1)} times a week like this one.`}` },
    }),
  ]
  const scene = s => scenes[Math.round(s.step)](s)

  const pace = [2300, 2900, 3400]
  const turnTo = (now, value) => {
    const low = Math.min(now.step, value), high = Math.max(now.step, value), hurry = Math.sqrt(Math.max(1, high - low)) * (value < now.step ? 2 : 1)
    return { set: { step: value, run: 6, lap: most }, ms: sum(pace.slice(low, high)) / hurry, ease: flat }
  }

  const head = ['Earned in trade', ...factions.map(one => one.name), 'Every wallet', 'Grew by', 'Share']
  const row = (name, ...cells) => head.map((_, i) => [name, ...cells][i] ?? '')
  const each = pick => factions.map(one => cr(pick(one)))
  const rows = () => [
    row('Start', '', '', '', '', cr(opening)),
    ...laps.map((lap, i) => row(`Week ${i + 1}`, ...each(one => one.trade[i]), cr(wallet[i + 1]), cr(lap), percent(shares[i]))),
    row('Six weeks', ...each(one => one.earned), '', cr(grew)),
    row('Not earned', ...each(one => one.borrowed)),
    row('Left if put back', ...each(one => one.left)),
    row('Goods on the shelves at the start', '', '', cr(shelves.stock)),
    row('Goods on the shelves now', '', '', cr(shelved)),
    ...next.map((value, i) => row(`Next lap, ${rungs[i].did}, projected`, cr(value))),
  ]

  G.figure('wheel', {
    claim: 'Four wallets doubled. Only one wheel turns by itself',
    rule: ['504', '505'],
    chip: () => ({ state: 'grown', figure: `+${percent(shares.at(-1))}`, word: 'this week, from trade alone' }),
    state: { step: 0, run: 6, lap: most },
    enter: () => [{ set: { step: 0, run: 0 }, ms: 0 }, { set: { run: 6 }, ms: 4400, ease: t => lerp(t, ease(t), 0.4) }, { set: { run: 6 }, ms: 500 }, { set: { step: 1 }, ms: 2300, ease: flat }],
    pick: { step: turnTo },
    grab: { lap: (now, { dy, began }, arg, v) => choose(began, -dy / plan(v).front.k / (most - L.result) * (next.length - 1)) },
    nudge: { lap: (now, { by }) => choose(now, by) },
    draw(seen, v) {
      const p = plan(v), s = { ...seen, run: Math.max(seen.run, 6 * part(seen.step, 1, 2)) }
      return { h: p.h, body: [
        lap(p, s),
        factions.map((one, i) => i && s.step >= 2.2 ? null : wheel(p, one, i, s)),
        factions.map((one, i) => words(p, one, i, s)),
        lesson(p, s, v), began(p, s), worth(p, s, v), rider(p, s), handle(p, s),
      ] }
    },
    controls: [{ kind: 'steps', key: 'step', label: 'From a full wallet to the next lap', names: ['Four wallets', 'Where it came from', 'Put it back', 'The next lap'] }],
    say: s => scene(s).say,
    sign: s => scene(s).sign,
    table: () => ({ head, rows: rows() }),
  })
}
