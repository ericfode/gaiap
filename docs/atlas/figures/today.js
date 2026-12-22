{
  const { G } = globalThis
  const { h, cr, num, count, clamp, range, sum, lantern: L } = G
  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))

  const promise = (id, all, done, due) => {
    const { name, trips, net, fuel, lost } = jobs[id]
    return {
      id, name, all, done, due, left: all - done, hours: 168 / trips, fuel: -sum(fuel) / trips,
      day: G.snap(net / 7, 100), spared: G.snap((net + sum(lost, ship => ship.value)) / 7, 100),
    }
  }
  const T = L.today = {
    dry: -12, fetched: 12, tanker: 72, ships: 2, trip: 36000,
    promises: [promise('outer', 46, 30, 12), promise('freight', 104, 62, 48), promise('guests', 95, 40, 72)],
    calm: ['exchange', 'ice', 'salvage'].map(id => jobs[id].name),
    owed: { by: 'Vega', amount: jobs.vega.back, due: 'Saturday' },
    owing: { to: 'Kestrel', amount: -G.steps(jobs.freight).find(step => step.place === 'Kestrel' && step.name === 'Docking').total, due: 'Tuesday' },
    water: L.supply.units * L.supply.price / 7,
  }

  const loses = one => one.day < 0
  const flying = one => one.left * one.hours
  const ready = (one, fuel) => fuel + flying(one)
  const late = (one, fuel) => ready(one, fuel) - one.due
  const lanes = T.promises.toSorted((a, b) => b.day - a.day)
  const worth = lanes.filter(one => !loses(one)), closing = lanes.find(loses), pair = G.list(worth.map(one => one.name))
  const daily = sum(worth, one => one.day), latest = Math.max(...worth.map(one => late(one, T.tanker)))
  const missed = fuel => worth.filter(one => late(one, fuel) > 0)
  const settled = centi => Math.ceil(centi / 100 - 0.5) * 100
  const gain = (fuel, extra) => settled((T.tanker - fuel) / 24 * (daily + extra) - T.trip)
  const later = fuel => settled((fuel - T.fetched) / 24 * daily)

  const week = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
  const dayOf = t => week[(Math.floor((t + 8) / 24) % 7 + 7) % 7]
  const noonOf = (day, from) => range(14).map(i => i * 24 - 164).find(t => t >= from && dayOf(t) === day)
  const hourOf = t => {
    const minutes = Math.round((t + 176) % 24 * 60)
    return `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`
  }
  const when = t => `${t > 0 && t < 16 ? 'tonight' : dayOf(t)} at ${hourOf(t)}`
  const span = hours => hours < 36 ? count(Math.max(1, Math.round(hours)), 'hour') : `${(hours / 24).toFixed(1)} days`
  const exact = hours => {
    const all = Math.round(Math.abs(hours)), days = Math.floor(all / 24), rest = all % 24
    return rest === 12 && days ? `${days}.5 days` : [days > 0 && count(days, 'day'), (rest > 0 || !days) && count(rest, 'hour')].filter(Boolean).join(' ')
  }
  const whole = centi => num(Math.abs(centi) / 100)
  const crew = `${G.word(T.ships)} ships`

  const first = -63, last = 121.5
  const ease = t => t * t * (3 - 2 * t)
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const flat = t => t

  const looks = {
    tall: { from: 0, scale: 0.000114, pitch: 126, even: 40, above: 36, gap: 34, roof: 48, deep: 52, size: 16, small: 14, loud: 22, pole: 28, flag: 16, debts: 58 },
    medium: { from: 118, scale: 0.0001, pitch: 122, even: 46, above: 46, gap: 42, roof: 34, deep: 58, size: 17, small: 15, loud: 26, pole: 38, flag: 20, debts: 52 },
    wide: { from: 140, scale: 0.0001, pitch: 122, even: 46, above: 46, gap: 42, roof: 34, deep: 58, size: 18, small: 15, loud: 34, pole: 38, flag: 20, debts: 38 },
  }
  const plan = ({ w, wide }) => {
    const tall = w < 640, look = looks[tall ? 'tall' : wide ? 'wide' : 'medium'], px = (w - look.from) / (last - first)
    const base = look.roof + look.deep, room = base - 18
    let y = base + 10
    const seats = Object.fromEntries(lanes.map((one, i) => {
      const high = one.day * look.scale
      y += loses(one) ? look.gap : look.above + high
      return [one.id, { late: { y: 8 + look.pitch * (i + 1), high: look.even }, cost: { y, high } }]
    }))
    const foot = y - closing.day * look.scale
    return { ...look, tall, wide, w, px, X: t => look.from + (t - first) * px, seats, base, room, foot, h: foot + look.debts + 6 }
  }

  const stage = step => ({ cost: ease(part(step, 0, 1)), told: part(step, 0.85, 1), cause: part(step, 1, 2), send: part(step, 2, 3) })
  const laneOf = (p, one, at) => {
    const { late, cost } = p.seats[one.id]
    return { y: lerp(late.y, cost.y - p.room * (1 - ease(part(at.cause, 0, 0.5))), at.cost), high: lerp(late.high, cost.high, at.cost) }
  }
  const fed = (one, s, at) => loses(one) ? Math.max(1 - at.send, s.all) : 1
  const restart = (one, s) => loses(one) && s.all === 0 ? T.tanker : s.fuel

  const bars = (p, one, from, many, { y, high }) => {
    const pitch = one.hours * p.px, wide = pitch - (p.tall ? -0.1 : Math.min(1.3, pitch * 0.3)), top = Math.min(y, y - high)
    return range(many).map(k => `M${p.X(from + k * one.hours).toFixed(1)} ${top.toFixed(1)}h${wide.toFixed(1)}v${Math.abs(high).toFixed(1)}h${(-wide).toFixed(1)}z`).join('')
  }
  const loads = (p, one, s, at, lane) => {
    const { y, high } = lane, shut = loses(one), from = restart(one, s), end = ready(one, from), shown = part(fed(one, s, at), 0.4, 1)
    const tone = shut ? s.all > 0 ? 'short' : 'soft' : 'trade', middle = y - high / 2
    const gone = 1 - part(at.send, 0, 0.2), clear = p.tall ? Math.max(gone, part(p.X(one.due) - p.X(from), 86, 100)) : gone
    const word = one === (p.tall ? lanes[0] : closing) ? clear * Math.max(1 - part(at.cost, 0, 0.3), part(at.cost, 0.93, 1)) : 0
    return [
      G.rule(p.from, y, lerp(p.X(one.due) + 8, Math.min(p.w, p.X(Math.max(one.due, end)) + 8), shown), y, { tone: 'ink', size: 1.5 }),
      G.shape(bars(p, one, T.dry - one.done * one.hours, one.done, lane), { fill: shut ? 'soft' : 'trade', fade: shut ? lerp(0.35, 0.2, at.send) : 1 }),
      shown > 0 && G.shape(bars(p, one, from, one.left, lane), { fill: tone, fade: 0.38 * shown }),
      shown > 0 && G.box(p.X(from), Math.min(y, y - high), flying(one) * p.px, Math.abs(high), { fill: 'none', line: tone, size: 1.5, fade: shown }),
      p.tall && G.text(p.X(T.dry - one.done * one.hours / 2), middle, `${one.done} of ${one.all}`, { size: p.small, weight: 700, at: 'middle', mid: true, tone: shut ? 'ink' : 'ground', fade: 1 - part(at.cost, 0, 0.3) }),
      G.text(p.tall ? p.X(from) + 14 : p.X(end) + 12, middle, 'projected', { size: p.small, tone: p.tall ? 'ink' : 'soft', mid: true, fade: word }),
    ]
  }

  const cost = (p, one, s, at, { y, high }) => {
    const size = Math.abs(high), shut = loses(one)
    const poses = [
      [p.X(one.due), y - size - 17, late(one, T.tanker) * p.px, 9],
      [p.X(0), Math.min(y, y - high), s.fuel * p.px, size],
      [p.X(T.dry), p.base - 8, (s.fuel - T.dry) * p.px, 8],
    ]
    const [x, top, w, deep] = poses[0].map((v, i) => lerp(lerp(v, poses[1][i], at.cost), poses[2][i], shut ? 0 : ease(part(at.cause, 0.3, 1))))
    const amount = `${whole(one.day)} cr`, middle = [x + w / 2, top + deep / 2], told = at.told * (1 - part(at.cause, 0, 0.25))
    const said = shut ? p.tall ? `saves\n${amount}\na day` : `saves ${amount} a day` : `${p.tall ? '' : 'costs '}${amount} a day`
    const most = shut ? p.wide ? 24 : 18 : clamp(deep * 0.4, 17, 28)
    return [
      G.box(x, top, w, deep, { fill: shut ? 'soft' : 'short', fade: shut ? 0.45 * (1 - part(at.cost, 0.1, 0.6)) : 1 }),
      shut && at.cost > 0.4 && G.box(x + 1, top + 1, w - 2, deep - 2, { fill: 'none', line: 'soft', fade: part(at.cost, 0.4, 1) * (1 - part(at.cause, 0, 0.4)) }),
      G.text(...middle, said, { size: Math.min(most, (w - 14) / G.width(said.split('\n')[shut && p.tall ? 1 : 0], 1, 800)), weight: 800, at: 'middle', mid: true, tone: shut ? 'ink' : 'ground', fade: told }),
    ]
  }

  const flag = (p, one, s, at, { y, high }) => {
    const again = part(at.send, 0.12, 0.35), fade = Math.max(1 - part(at.cost, 0, 0.18), again), shut = loses(one), back = again > 0
    if (fade <= 0) return null
    const x = p.X(one.due), top = y - Math.max(0, high), rise = top - (back && shut ? 28 : back && p.tall ? 0 : p.pole)
    const hours = other => late(other, back ? s.fuel : T.tanker), over = hours(one), behind = worth.filter(other => hours(other) > 0)
    const loud = p.tall ? p.loud : Math.min(p.loud, ...behind.map(other => latest * (p.w - p.X(other.due) - p.flag - 10) / hours(other) / G.width(`${span(hours(other))} late`, 1, 800)))
    const size = over > 0 && !shut ? Math.max(p.small + 1, loud * over / latest) : p.size
    const spot = [p.tall ? p.w : x + p.flag + 10, top - (p.tall ? back ? 14 : 36 : 20 + size * 0.22)]
    const look = { size, weight: 800, at: p.tall ? 'end' : 'start', halo: back }
    return G.group([
      back && over > 0 && !shut && G.box(x, top - (p.tall ? 9 : 17), over * p.px, p.tall ? 6 : 9, { fill: 'short' }),
      G.rule(x, y, x, rise, { tone: 'ink', size: 2.5 }),
      G.icon('flag', x + p.flag * 0.28, rise + p.flag * 0.417, p.flag),
      over > 0 && !shut && G.text(...spot, `${span(over)} late`, { ...look, tone: 'short' }),
      over <= 0 && G.text(...spot, 'on time', { ...look, size: p.tall ? 17 : 22, fade: at.send === 1 ? 1 : part(-over, 0, 1.5) }),
      over <= 0 && !p.tall && G.text(spot[0], spot[1] + 20, 'projected', { size: p.small, tone: 'soft', fade: part(at.send, 0.9, 1) }),
      shut && !back && G.text(...spot, `${span(over)} late, but being closed`, { ...look, size: p.small, weight: 600, tone: 'soft' }),
    ], { fade })
  }

  const label = (p, one, at, { y, high }) => {
    const top = p.tall ? y - Math.max(0, high) - lerp(36, 14, at.cost) : lerp(y - 24, y - high / 2 + 4, at.cost)
    const aside = [p.tall ? p.w : 0, p.tall ? top : top + 22], look = { size: p.small, at: p.tall ? 'end' : 'start', tone: 'soft', halo: true }
    return G.group([
      G.text(0, top, one.name, { size: p.size, weight: 800, halo: true }),
      G.rule(0, top + 4, G.width(one.name, p.size, 800), top + 4, { tone: 'trade', size: 2 }),
      !p.tall && G.text(0, top + 22, `${one.done} of ${one.all} loads`, { size: p.small, fade: 1 - part(at.cost, 0, 0.3) }),
      G.text(...aside, loses(one) ? 'being closed' : `${span(late(one, T.tanker))} late`, { ...look, fade: at.told * (loses(one) && !p.tall ? 1 : 1 - part(at.send, 0, 0.12)) }),
      G.box(-4, top - 22, p.tall ? 84 : 112, 44, { fill: 'transparent', tap: `open:${one.id}`, label: `Open ${one.name}` }),
    ], { k: `name-${one.id}` })
  }

  const bubble = (x, y, w, high) => G.shape(`M${x + 8} ${y}h${w - 16}a8 8 0 0 1 8 8v${high - 16}a8 8 0 0 1 -8 8h${16 - w}a8 8 0 0 1 -8 -8v${34 - high}l-10 -6 10 -6v-6a8 8 0 0 1 8 -8z`, { fill: 'ground', line: 'ink', size: 2 })
  const call = (p, s, at) => {
    const { y } = p.seats[closing.id].cost, x = p.X(closing.due) + p.flag + 14, top = y - 27
    const room = p.w - x - (p.wide ? 224 : 24), title = p.tall ? `Call before ${hourOf(closing.due)}` : G.fit([`Call ${closing.name}’s buyers`, 'Call its buyers'], room, p.size, 800)
    const why = G.fit([`${closing.left} loads due tonight will not come`, `${closing.left} loads will not come`], room, p.small)
    const wide = Math.max(G.width(title, p.size, 800), G.width(why, p.small, 500)) + 24
    return G.group([
      bubble(x, top, wide, 54),
      G.text(x + 12, top + 23, title, { size: p.size, weight: 800 }),
      G.text(x + 12, top + 43, why, { size: p.small }),
    ], { k: 'call', fade: part(at.send, 0.88, 1) * (1 - s.all) })
  }
  const choice = (p, s, at) => {
    if (at.send <= 0.85) return null
    const { y } = p.seats[closing.id].cost, on = s.all, loss = `loses ${whole(closing.day)}`, look = { size: p.size, weight: 800, tone: 'short', fade: part(on, 0.5, 1) }
    const text = `Fuel ${closing.name} too`, wide = 54 + G.width(text, p.small, 600), x = p.w - wide, middle = y - p.gap / 2
    const from = p.X(s.fuel), end = p.X(ready(closing, s.fuel)) + 14, long = `${span(late(closing, s.fuel))} late, and ${loss} cr a day`, short = `${loss}\na day`, fits = words => end + G.width(words, p.size, 800) < p.w
    return [
      p.tall ? G.text(p.w, y - 14, `${loss} a day`, { ...look, at: 'end', halo: true })
        : p.wide && fits(long) ? G.text(end, y + 44, long, { ...look, mid: true })
        : fits(loss) ? G.text(end, y + 34, short, { ...look, mid: true }) : G.text(from - 12, y + 34, short, { ...look, mid: true, at: 'end' }),
      p.wide && G.group([
        G.box(x - 4, middle - 22, wide + 8, 44, { fill: 'transparent' }),
        G.box(x + 1.5, middle - 12, 43, 24, { r: 12, fill: on > 0.5 ? 'ink' : 'ground', line: 'ink', size: 3 }),
        G.dot(x + lerp(13.5, 32.5, on), middle, 7.5, { fill: on > 0.5 ? 'ground' : 'ink' }),
        G.text(x + 54, middle, text, { size: p.small, weight: 600, mid: true }),
      ], { tap: 'all', on: on > 0.5, label: text, fade: part(at.send, 0.85, 1) }),
    ]
  }

  const axis = p => {
    const x = p.X(0), said = p.wide ? `Now, ${dayOf(0)} ${hourOf(0)}` : 'Now', half = G.width(said, 15, 800) / 2
    const clear = (at, room) => Math.abs(at - x) > half + room && at + room < p.w
    return [
      range(7).map(i => p.X(i * 24 - 32)).filter(at => clear(at, 8)).map(at => G.rule(at, 3, at, 18, { tone: 'rule', size: 1.5 })),
      range(8).map(i => i * 24 - 44).filter(t => clear(p.X(t), 17)).map(t => G.text(p.X(t), 15, dayOf(t).slice(0, 3), { size: 14, tone: 'soft', at: 'middle' })),
      G.text(x, 15, said, { size: 15, weight: 800, at: 'middle' }),
      G.rule(x, 22, x, p.foot, { tone: 'ink', size: 3 }),
    ]
  }

  const before = t => sum(T.promises, one => one.fuel * clamp((T.dry - t) / one.hours, 0, one.done))
  const after = (t, share) => sum(T.promises, one => share(one) * one.fuel * Math.max(0, one.left - t / one.hours))
  const tank = (p, s, at) => {
    if (at.cause <= 0) return null
    const dry = p.X(T.dry), back = p.X(s.fuel), grown = part(at.cause, 0.55, 1), share = one => fed(one, s, at)
    const edge = points => points.map(([t, level]) => `L${p.X(t).toFixed(1)} ${(p.base - level / before(first) * p.deep).toFixed(1)}`).join('')
    const spent = range(40).map(i => lerp(first, T.dry, i / 39)).map(t => [t, before(t)])
    const coming = [0, ...T.promises.map(flying).toSorted((a, b) => a - b)].map(t => [s.fuel + t, after(t, share)])
    const reach = lerp(p.seats[worth.at(-1).id].cost.y, p.foot, fed(closing, s, at))
    return G.group([
      G.shape(`M${p.X(first)} ${p.base}${edge(spent)}Z`, { fill: 'goods', line: 'goods-edge', size: 1.5 }),
      G.shape(`M${back} ${p.base}${edge(coming)}Z`, { fill: 'goods', fade: 0.4 }),
      G.shape(`M${back} ${p.base}${edge(coming)}Z`, { line: 'goods-edge', size: 1.5 }),
      G.rule(p.from, p.base, p.w, p.base, { tone: 'ink', size: 1.5 }),
      G.rule(dry, p.base, dry, lerp(p.base, p.foot, grown), { tone: 'goods-edge', size: 3 }),
      G.track([[back, p.base], [back, lerp(p.base, reach, grown)]], { tone: 'goods-edge', size: 7, style: 'planned', cap: 'butt' }),
      p.tall ? G.text(0, p.roof - 7, 'Borealis fuel', { size: p.small, weight: 700 }) : [G.text(0, p.base - 23, 'Borealis', { size: p.size, weight: 800 }), G.text(0, p.base - 2, 'fuel tank', { size: p.small })],
      G.text(p.X(0) + 9, p.base - 18, [`Dry since ${dayOf(T.dry)} ${hourOf(T.dry)}`, `Dry since ${dayOf(T.dry)}`, `Dry since ${dayOf(T.dry).slice(0, 3)}`], { size: p.tall ? 14 : 20, weight: 800, tone: 'short', room: back - p.X(0) - 14, fade: part(at.cause, 0.93, 1) * (1 - part(at.send, 0, 0.2)) }),
    ], { fade: part(at.cause, 0.45, 0.8), k: 'tank' })
  }
  const hole = (p, s, at) => at.cause > 0 && G.box(p.X(T.dry), p.roof, (s.fuel - T.dry) * p.px, p.foot - p.roof, { fill: 'zone', fade: part(at.cause, 0.45, 0.9), k: 'hole' })

  const arrival = (p, s, at) => {
    if (at.cause <= 0) return null
    const x = p.X(s.fuel), t = Math.round(s.fuel), hour = `${t < 16 ? '' : 'on '}${when(t)}`, ours = at.send > 0.5
    const high = after(0, one => fed(one, s, at)) / before(first) * p.deep, y = p.base - high - 9, size = p.size + (ours && p.wide ? 2 : -1), weight = ours ? 800 : 700
    const names = ours ? [`${G.capital(crew)} bring fuel ${hour}`, `Fuel ${hour}`, 'Fuel'] : [`Next tanker ${when(T.tanker)}`, `Next tanker ${dayOf(T.tanker)}`, `Tanker ${dayOf(T.tanker)}`]
    const said = p.tall ? names[1] : G.fit(names, p.w - x - 12, size, weight), next = x + 22 + G.width(said, size, weight)
    const fade = part(at.cause, 0.85, 1) * Math.abs(1 - 2 * at.send)
    return G.group([
      p.tall ? G.text(p.w, p.roof - 7, said, { size: ours ? 16 : p.small, weight, at: 'end', fade }) : G.text(x + 12, y, said, { size, weight, fade, halo: true }),
      ours && !p.tall && t < T.tanker && G.text(next, y, `${exact(T.tanker - t)} before the tanker`, { size: p.small, room: p.w - next, fade }),
      at.send > 0.85 && G.knob(x, p.base, { r: 15, grab: 'fuel', label: 'Fuel arrives', said: hour, now: t, low: T.fetched, high: T.tanker, fade: part(at.send, 0.85, 1) }),
      ours && x - p.X(0) > 60 && G.group([32, 52].map(back => h`<g transform="translate(${x - back} ${p.base - 22}) rotate(90)">${G.icon('ship', 0, 0, 19)}</g>`), { fade: part(at.send, 0.5, 0.75) }),
    ], { k: 'arrival' })
  }

  const debts = p => {
    const y = p.h - 6, two = p.h - p.foot > 50
    const owes = two ? [`${T.owed.by} owes ${cr(T.owed.amount)},\nask for it`, `${T.owed.by} owes ${whole(T.owed.amount)},\nask for it`] : [`${T.owed.by} owes ${cr(T.owed.amount)} since ${T.owed.due}, ask for it`, `${T.owed.by} owes ${cr(T.owed.amount)}, ask for it`]
    const owed = `${T.owing.to} gets ${cr(T.owing.amount)}${two ? '\n' : ' '}on ${T.owing.due}`
    const spots = [[noonOf(T.owed.due, first), owes], [noonOf(T.owing.due, 0), owed]]
    const ends = [p.X(spots[1][0]) - 6, p.w]
    return G.group([
      G.rule(p.from, y, p.w, y, { tone: 'rule', size: 1.5 }),
      !p.tall && G.text(0, y - 6, 'Debts', { size: p.small, weight: 700 }),
      spots.map(([t, said], i) => [
        G.rule(p.X(t), y, p.X(t), y - (two ? 38 : 24), { tone: 'ink', size: 2 }),
        G.icon('flag', p.X(t) + 3.5, y - (two ? 38 : 24) + 5, 12),
        G.text(p.X(t) + 14, y - (two ? 25 : 6), said, { size: p.small, room: ends[i] - p.X(t) - 14 }),
      ]),
    ], { k: 'debts' })
  }

  const move = (now, fuel) => ({ fuel: clamp(fuel, T.fetched, T.tanker) })
  const flip = now => ({ set: { all: now.all ? 0 : 1 }, ms: 1100 })

  G.figure('today', {
    claim: 'One dry tank holds up two jobs that pay',
    rule: ['1007', '1005', '504'],
    state: { step: 0, fuel: T.fetched, all: 0 },
    rest: { step: 3 },
    enter: () => G.walk(2, 3, 2200),
    order: () => ({ does: 'Send fuel to Borealis tonight', why: `Its tank is dry. ${pair} stand still until it comes.`, gain: gain(T.fetched, 0), each: 'once', due: 'tonight', sure: true }),
    pick: {
      step: (now, step) => {
        const way = Math.sign(step - now.step), many = Math.max(1, Math.abs(step - now.step))
        return range(many).map(i => {
          const to = now.step + way * (i + 1)
          return { set: { step: to, fuel: to === 3 ? T.fetched : now.fuel, all: 0 }, ms: many > 1 ? 1100 : 1800, ease: Math.max(to, to - way) === 3 ? ease : flat }
        })
      },
      all: flip,
    },
    tap: { open: (now, id) => { location.hash = `job-${id}` }, all: flip },
    grab: { fuel: (now, { x }, arg, v) => move(now, Math.round((x - plan(v).from) / plan(v).px + first)) },
    nudge: { fuel: (now, { by }) => move(now, now.fuel + by) },
    draw(state, v) {
      const at = stage(state.step), p = plan(v), s = { ...state, fuel: lerp(T.tanker, state.fuel, at.send) }
      const rows = lanes.map(one => [one, laneOf(p, one, at)]), each = (name, draw) => rows.map(([one, lane]) => G.group(draw(p, one, s, at, lane), { k: `${name}-${one.id}` }))
      return { h: p.h, body: [
        hole(p, s, at), each('loads', loads), tank(p, s, at), axis(p), each('cost', cost), each('flag', flag),
        rows.map(([one, lane]) => label(p, one, at, lane)), call(p, s, at), choice(p, s, at), arrival(p, s, at), debts(p),
      ] }
    },
    controls: (s, v) => [
      { kind: 'steps', key: 'step', label: 'From alarm to order', names: ['How late', 'What waiting costs', 'What stops them', 'Send fuel'] },
      s.step === 3 && !v.wide && { kind: 'switch', key: 'all', label: `Fuel ${closing.name} too` },
    ],
    say: (s, v) => {
      if (s.step === 0) return `${v.w < 640 ? 'Numbers count loads, flags are promises' : 'Each bar is one load, each flag a promise'}. If nobody acts, all three jobs finish late.`
      if (s.step === 1) return `The taller a job, the more a day of flying brings. ${closing.name} hangs below its line: it loses money when it flies.`
      if (s.step === 2) return `All three stopped on ${when(T.dry)}, when the tank at Borealis ran dry. The next tanker comes on ${when(T.tanker)}.`
      if (s.all) return `Last week ${closing.name} lost ${G.word(jobs.outer.lost.length)} ships and more money than ${pair} earned together.`
      if (s.fuel === T.fetched) return `${G.capital(crew)} without a job can bring it. ${pair} finish on time, projected. ${closing.name} closes, so it needs a call, no fuel.`
      const behind = missed(s.fuel)
      const kept = behind.length === 0 ? 'both still finish on time' : `${G.list(behind.map(one => one.name))} ${behind.length > 1 ? 'finish' : 'finishes'} late`
      return `With fuel ${s.fuel < 16 ? '' : 'on '}${when(s.fuel)}, ${kept}. Every day of waiting costs ${whole(daily)} cr.`
    },
    sign: s => {
      if (s.step === 0) return { state: 'short', word: 'All three are late', note: `Two of them pay. ${closing.name} is being closed.`, open: ['job-outer', 'See why'] }
      if (s.step === 1) return { state: 'short', word: 'Waiting costs', figure: `${whole(daily)} cr`, note: `Every day that ${pair} stand still.` }
      if (s.step === 2) return { state: 'short', word: 'One dry tank', figure: `${(T.tanker - T.dry) / 24} days`, note: 'Without fuel until the next tanker, if nobody acts.' }
      if (s.all) return { state: 'short', word: 'Worse than waiting', figure: cr(gain(s.fuel, closing.day), { sign: true }), note: `Projected. ${closing.name} is being closed.`, open: ['job-outer', 'See why'] }
      const sooner = `${exact(T.tanker - s.fuel)} sooner at ${whole(daily)} a day, less ${whole(T.trip)} for the trip.`
      if (s.fuel === T.fetched) return { state: 'funded', word: 'Send fuel to Borealis', figure: cr(gain(s.fuel, 0), { sign: true }), note: sooner }
      const word = ['Later, but on time', 'One job is late', 'Two jobs are late'][missed(s.fuel).length]
      return { state: missed(s.fuel).length ? 'short' : 'unknown', word, brief: 'Costs against tonight', figure: cr(-later(s.fuel)), note: `Against fuel tonight: ${exact(s.fuel - T.fetched)} later, at ${whole(daily)} a day.` }
    },
    table: s => {
      const hours = t => `${dayOf(t).slice(0, 3)} ${hourOf(t)}`, sent = s.step === 3 ? s.fuel : T.fetched
      const behind = (one, fuel) => `${exact(late(one, fuel))} ${late(one, fuel) > 0 ? 'late' : 'early'}`
      const each = (name, tell) => [name, ...lanes.map(tell)], one = (name, value) => [name, value, '', '']
      const sooner = (T.tanker - sent) / 24
      return {
        head: ['', ...lanes.map(one => one.name)],
        rows: [
          each('Loads promised', one => one.all), each('Loads done', one => one.done), each('Loads still owed', one => one.left), each('Due', one => hours(one.due)),
          each('Loads a day, last week', one => (24 / one.hours).toFixed(2)), each('A day of flying brings', one => cr(one.day)), each('The same if no ship is lost', one => cr(one.spared)),
          each('Water from Deep ice a day, counted as free', one => one.id === L.supply.to ? cr(T.water) : ''),
          each(`Ready with the tanker on ${hours(T.tanker)}`, one => hours(ready(one, T.tanker))), each('Against the promise', one => behind(one, T.tanker)),
          each(`Ready with fuel on ${hours(sent)}`, one => hours(ready(one, sent))), each('Against the promise', one => behind(one, sent)),
          each('Fuel for the loads still owed, counted above', one => cr(Math.round(one.left * one.fuel))),
          each(`Fuel ${exact(T.tanker - sent)} sooner brings`, one => cr(Math.round(sooner * one.day))),
          one('The extra trip burns', cr(T.trip)), one(`Gain with ${pair} fueled, projected`, cr(Math.round(gain(sent, 0)))), one(`The same if ${jobs[L.supply.to].name} paid ${cr(L.supply.price)} for each water`, cr(Math.round(gain(sent, -T.water)))),
          one('Gain with all three fueled, projected', cr(Math.round(gain(sent, closing.day)))), one('The same if no ship is lost', cr(Math.round(gain(sent, closing.spared)))),
          one(G.list(T.calm), 'on time'), one(`${T.owed.by} owes, due ${T.owed.due}`, cr(T.owed.amount)), one(`Owed to ${T.owing.to}, due ${T.owing.due}`, cr(T.owing.amount)),
        ],
      }
    },
  })
}
