{
  const { G } = globalThis
  const { h, cr, num, clamp, range, sum, lantern: L } = G

  const { opening, laps } = L.wallet
  const climb = (from, steps) => steps.reduce((all, step) => [...all, all.at(-1) + step], [from])
  const wallet = climb(opening, laps), turns = laps.length, today = wallet.at(-1), grew = today - opening

  const booked = one => {
    const earned = sum(one.trade)
    return { ...one, earned, borrowed: grew - earned, left: opening + earned, mondays: climb(opening, one.trade) }
  }
  L.wheel = {
    wallet,
    shares: laps.map((lap, i) => lap / wallet[i]),
    factions: [
      { id: 'lantern', name: L.name, tone: 'trade', trade: laps },
      { id: 'owners', name: 'Owners pay in', tone: 'fund', icon: 'person', trade: [-200000, -260000, -310000, -390000, -440000, -520000] },
      { id: 'shelves', name: 'Shelves run empty', tone: 'goods', icon: 'crate', trade: [-140000, -190000, -240000, -270000, -330000, -380000], stock: 15000000 },
      { id: 'bills', name: 'Bills pile up', tone: 'soft', icon: 'ticket', trade: [-80000, -130000, -190000, -210000, -260000, -310000] },
    ].map(booked),
  }
  const { factions, shares } = L.wheel
  const [lantern, owners, shelves, bills] = factions
  const shelved = shelves.stock - shelves.borrowed

  const ease = t => t * t * (3 - 2 * t)
  const settle = t => 1 - (1 - t) ** 3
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
  const across = side.left + side.right, high = 1 + side.down, core = opening / today

  const row = (v, tall, room) => {
    const columns = tall ? 2 : 4, r = tall ? Math.min(78, (v.w - 12) / 2 / across) : Math.min(140, (v.w - (v.wide ? 96 : 48)) / 4 / across)
    const broad = r * across, pitch = Math.min((v.w - broad) / (columns - 1), broad + 72), left = (v.w - broad - pitch * (columns - 1)) / 2
    const under = tall ? 70 : 66, top = tall ? 30 : (room - r * high - under) / 2 + 22
    return { r, pitch, seat: i => ({ x: left + r * side.left + i % columns * pitch, y: top + r + Math.floor(i / columns) * (r * high + under), k: r / today }) }
  }
  const apart = (v, tall, room) => {
    if (tall) {
      const r = Math.min(105, (v.w - 24) / 6 / core), top = 8 + r
      return { r, pitch: v.w / 3, seat: i => i ? { x: [2.5, 0.5, 1.5][i - 1] * v.w / 3, y: top + r * side.down + 34 + r, k: r / today } : { x: r * side.left, y: top, k: r / today } }
    }
    const r = Math.min((v.w - 76) / (across + 6 * core), (room - 58) / high), gap = (v.w - 4 - r * (across + 6 * core)) / 3
    return { r, pitch: 2 * r * core + gap, seat: i => ({ x: 2 + (i ? r * across + gap * i + r * core * (2 * i - 1) : r * side.left), y: 20 + r, k: r / today }) }
  }
  const plan = v => {
    const tall = v.w < 640, room = tall ? 474 : v.wide ? 424 : 352
    return { tall, w: v.w, h: room, title: v.wide ? 18 : 15, note: v.wide ? 16 : 14, row: row(v, tall, room), apart: apart(v, tall, room) }
  }

  const place = (p, i, s) => {
    const a = p.row.seat(i), b = p.apart.seat(i), t = ease(part(s.step, 1.36, 1.94))
    return { x: lerp(a.x, b.x, t), y: lerp(a.y, b.y, t), k: lerp(a.k, b.k, t) }
  }
  const returned = (i, s) => i ? settle(part(s.step, 1 + i * 0.1, 1.46 + i * 0.1)) : 0

  const tips = {
    lantern: `Trade earned all of it. The six laps added ${G.list(shares.map(percent))}.`,
    owners: `Its owners paid in ${whole(owners.borrowed)}, and trade lost ${whole(-owners.earned)}. Without its owners ${whole(owners.left)} would be left.`,
    shelves: `It sold ${whole(shelves.borrowed)} of goods and bought none back. ${whole(shelved)} is left. At this week’s pace that is gone on Tuesday, an estimate.`,
    bills: `It owes ${whole(bills.borrowed)}. If it paid today, ${whole(bills.left)} would be left.`,
  }

  const look = ({ tone }) => tone === 'goods' ? { fill: 'goods', line: 'goods-edge', size: 1.5 } : { fill: tone }
  const thick = c => c.k * today * 0.2
  const push = (c, one, gone, rim) => {
    const wide = thick(c), long = one.borrowed * gone * c.k, head = Math.min(long, wide * 0.8), x = c.x - long / 2, y = c.y - rim * c.k - wide * 0.86
    return gone > 0 && [
      G.shape(`M${x} ${y - wide / 2}h${long - head}v${-wide * 0.24}l${head} ${wide * 0.74}l${-head} ${wide * 0.74}v${-wide * 0.24}h${head - long}Z`, look(one)),
      G.icon(one.icon, x + wide * 0.62, y, wide * 0.7, { tone: one.tone === 'goods' ? 'on-goods' : 'ground', fade: part(gone, 0.6, 0.9) }),
    ]
  }

  const wheel = (p, one, i, s) => {
    const c = place(p, i, s), gone = returned(i, s), flood = turns * ease(part(s.step, 0.04, 0.96))
    const own = t => during(one.mondays, t), rim = t => lerp(full(t), own(t), gone), start = () => opening
    const from = Math.max(0, flood - 1)
    const r0 = opening * c.k, away = 1 - part(s.step, 0, 0.3), grown = grew - one.borrowed * gone, alone = part(s.step, 1.84, 2)
    const turn = i ? 0 : 360 * ease(part(s.step, 1.04, 1.96))
    return G.group([
      G.dot(c.x, c.y, r0, { fill: 'zone' }),
      h`<g transform="rotate(${turn} ${c.x} ${c.y})">${[
        gone > 0 && G.shape(band(c, start, own, from, flood), { fill: 'short' }),
        flood > 0 && gone < 1 && G.shape(i ? band(c, rim, own, from, flood) : band(c, own, start, from, flood), look(one)),
        flood < turns && G.shape(line(c, rim, flood, turns), { line: 'ink', size: 2.5, cap: 'butt' }),
        from > 0 && G.shape(line(c, rim, 0, from), { line: 'ground', size: 2, cap: 'butt', fade: 1 - gone }),
      ]}</g>`,
      G.dot(c.x, c.y, r0, { fill: 'none', line: 'ink', size: 1 + flood / turns }),
      G.rule(c.x, c.y - r0, c.x, c.y - today * c.k - 14, { tone: 'ink', size: 1.5, fade: i ? 1 - part(gone, 0, 0.3) : 1 }),
      push(c, one, gone, Math.max(opening, rim(turns))),
      away > 0 && rider(c, away, p.row.r < 110),
      G.text(c.x, c.y - r0 * 0.1 * alone, whole(grown, s.step > 1 || r0 > 50), { size: Math.max(13, Math.round(r0 * lerp(0.31, 0.35, part(s.step, 1.36, 1.94)))), weight: 800, at: 'middle', mid: true, tone: grown < 0 ? 'short' : 'ink' }),
      G.text(c.x, c.y + r0 * 0.4, 'by trade', { size: p.note, weight: 600, at: 'middle', fade: alone }),
    ], { k: `wheel-${one.id}`, ...s.step >= 1 && { tip: tips[one.id], label: `${whole(grown, true)} by trade. ${tips[one.id]}` } })
  }

  const rider = (c, fade, small) => {
    const [x, y] = spot(c, today, 0)
    return G.train({ at: () => ({ x, y, angle: 0 }) }, 1, { tone: 'ink', fade, long: small ? 18 : 22, high: small ? 10 : 12 })
  }

  const along = (c, text, size, id, fade) => {
    const path = t => full(turns - 1 + t) + 9 / c.k, turn = text && !G.bare ? (G.width(text, size, 700) + 8) / (2 * Math.PI * path(0.1) * c.k) : 0
    const begin = 0.025, end = begin + turn, tip = end + (G.bare ? 0.2 : 0.05), rail = t => path(t) + 4 / c.k, [x, y] = spot(c, rail(tip), tip)
    return G.group([
      turn > 0 && [
        h`<path id="${id}" d="${line(c, path, begin, 0.5)}" fill="none"/>`,
        h`<text font-size="${size}" font-weight="700" fill="var(--ink)" data-halo stroke="var(--ground)" stroke-width="3" paint-order="stroke"><textPath href="#${id}">${text}</textPath></text>`,
      ],
      G.shape(line(c, rail, end, tip), { line: 'ink', size: 2.5 }),
      h`<path d="M-1 -6L10 0L-1 6Z" transform="translate(${x} ${y}) rotate(${tip * 360})" fill="var(--ink)"/>`,
    ], { fade, k: `along-${id}` })
  }

  const lesson = (p, s, v) => {
    const c = p.row.seat(0), fade = 1 - part(s.step, 1, 1.12)
    return fade > 0 && G.group([
      G.text(c.x, c.y - today * c.k - 20, 'Monday', { size: p.note, weight: 600, at: 'middle' }),
      along(c, p.tall ? 'one week' : 'one lap is one week', p.note, `${v.id}-lap`),
    ], { fade, k: 'lesson' })
  }

  const others = ['Second faction', 'Third faction', 'Fourth faction']
  const came = {
    lantern: [`${whole(lantern.earned)} earned in trade`, `${whole(lantern.earned)} earned`],
    owners: [`${whole(owners.borrowed)} from its owners`, `${whole(owners.borrowed)} from owners`, `${whole(owners.borrowed)} paid in`],
    shelves: [`${whole(shelves.borrowed)} sold off, ${whole(shelved)} left`, `${whole(shelves.borrowed)} sold off`],
    bills: [`${whole(bills.borrowed)} not paid yet`, `${whole(bills.borrowed)} unpaid`],
  }

  const words = (p, one, i, s) => {
    const { x, y } = p.row.seat(i), at = y + p.row.r * side.down + 30, away = 1 - part(s.step, 1, 1.12)
    const shown = n => Math.max(0, 1 - Math.abs(s.step - n) * 2.6) * away
    const say = (text, down, o) => G.text(x, at + down, text, { size: p.note, weight: 600, at: 'middle', room: Math.min(p.row.pitch - 12, 2 * x, 2 * (p.w - x)), ...o })
    const title = { size: p.title, weight: 800 }
    return [
      i > 0 && say(others[i - 1], 0, { ...title, fade: shown(0) }),
      say(one.name, 0, { ...title, fade: i ? s.step > 1 ? away : shown(1) : away }),
      say(came[one.id], p.note + 7, { fade: shown(1) }),
    ]
  }

  const pushers = { owners: 'its owners', shelves: 'goods sold off', bills: 'unpaid bills' }
  const verdicts = (p, s, v) => {
    const fade = part(s.step, 1.84, 2)
    if (fade <= 0) return null
    const c = p.apart.seat(0), { r, pitch } = p.apart, title = { size: p.title, weight: 800 }, note = { size: p.note, weight: 600 }
    return G.group([
      along(c, `this week ${whole(laps.at(-1), true)}`, p.note, `${v.id}-last`),
      p.tall ? [G.text(c.x + r * side.right + 30, c.y + 30, L.name, title), G.text(c.x + r * side.right + 30, c.y + 52, 'all of it\nfrom trade', note)]
        : G.text(c.x, c.y + r * side.down + 30, L.name, { ...title, at: 'middle' }),
      factions.slice(1).map((one, n) => {
        const spot = p.apart.seat(n + 1), { x, y } = spot
        return [
          G.text(x, y - r * core - thick(spot) * 1.6 - 8, whole(one.borrowed), { ...note, at: 'middle' }),
          G.text(x, y + r * core + 28, `Pushed by${v.wide ? ' ' : '\n'}${pushers[one.id]}`, { ...title, size: p.note, at: 'middle', }),
        ]
      }),
    ], { fade, k: 'verdicts' })
  }

  const scenes = [
    {
      say: `One lap is one week, and further out is more money. In six weeks each wallet went from ${whole(opening)} to ${whole(today)}.`,
      sign: { state: 'unknown', word: 'Healthy?', figure: cr(G.snap(grew, 100), { sign: true }), note: 'The wallet cannot say how.' },
    },
    {
      say: `Only ${L.name} earned its growth in trade. The rest came from owners, goods never replaced and bills left unpaid.`,
      sign: { state: 'short', word: 'Not earned', figure: `${factions.filter(one => one.borrowed).length} of ${factions.length}`, note: `Trade alone made only ${L.name} grow.` },
    },
    {
      say: `Put back what came from outside, and three wheels end smaller than they began. ${L.name}’s keeps every lap, good weeks and bad: ${percent((today / opening) ** (1 / laps.length) - 1)} a week on average.`,
      sign: { state: 'grown', word: 'Turns by itself', figure: `+${percent(shares.at(-1))}`, note: `This week trade added ${cr(G.snap(laps.at(-1), 100))}.` },
    },
  ]
  const scene = s => scenes[Math.round(s.step)]

  const head = ['Earned in trade', ...factions.map(one => one.name), 'Every wallet', 'Grew by', 'Share']
  const entry = (name, ...cells) => head.map((_, i) => [name, ...cells][i] ?? '')
  const each = pick => factions.map(one => cr(pick(one)))
  const rows = [
    entry('Start', '', '', '', '', cr(opening)),
    ...laps.map((lap, i) => entry(`Week ${i + 1}`, ...each(one => one.trade[i]), cr(wallet[i + 1]), cr(lap), percent(shares[i]))),
    entry('Six weeks', ...each(one => one.earned), '', cr(grew)),
    entry('Not earned', ...each(one => one.borrowed)),
    entry('Left if put back', ...each(one => one.left)),
    entry('Goods on the shelves at the start', '', '', cr(shelves.stock)),
    entry('Goods on the shelves now', '', '', cr(shelved)),
  ]

  G.figure('wheel', {
    claim: 'Four wallets doubled. Only one wheel turns by itself',
    rule: ['504', '502'],
    chip: () => ({ state: 'grown', figure: `+${percent(shares.at(-1))}`, word: 'this week, from trade alone' }),
    state: { step: 0 },
    rest: { step: 2 },
    enter: () => G.walk(1, 2, 2300),
    pick: { step: (now, step) => ({ set: { step }, ms: 2300 * Math.sqrt(Math.abs(step - now.step)) / (step < now.step ? 2 : 1), ease: t => t }) },
    draw(s, v) {
      const p = plan(v)
      return { h: p.h, body: [factions.map((one, i) => wheel(p, one, i, s)), factions.map((one, i) => words(p, one, i, s)), lesson(p, s, v), verdicts(p, s, v)] }
    },
    controls: [{ kind: 'steps', key: 'step', label: 'From a full wallet to what trade made of it', names: ['Four wallets', 'Where it came from', 'Put it back'] }],
    say: s => scene(s).say,
    sign: s => scene(s).sign,
    table: () => ({ head, rows }),
  })
}
