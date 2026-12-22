{
  const { G } = globalThis
  const { cr, num, count, clamp, range, sum, lantern: L } = G
  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))

  const promise = (id, all, done, due) => {
    const { name, trips, net, fuel, lost } = jobs[id]
    return {
      id, name, all, done, due, left: all - done, hours: 168 / trips, fuel: -sum(fuel) / trips,
      day: Math.round(net / 7), spared: Math.round((net + sum(lost, ship => ship.value)) / 7),
    }
  }
  const T = L.today = {
    dry: -12, fetched: 12, tanker: 72, ships: 2, trip: 36000,
    promises: [promise('outer', 46, 30, 12), promise('freight', 104, 62, 48), promise('guests', 95, 40, 72)],
    calm: ['exchange', 'ice', 'salvage'].map(id => jobs[id].name),
    owed: { by: 'Vega', amount: jobs.vega.back, due: 'Saturday' },
    owing: { to: 'Kestrel', amount: -G.steps(jobs.freight).find(step => step.place === 'Kestrel' && step.name === 'Docking').total, due: 'Tuesday' },
  }

  const loses = one => one.day < 0
  const ready = (one, fuel) => fuel + one.left * one.hours
  const late = (one, fuel) => ready(one, fuel) - one.due
  const byLate = T.promises.toSorted((a, b) => late(b, T.tanker) - late(a, T.tanker))
  const byCost = T.promises.toSorted((a, b) => b.day - a.day)
  const worth = byCost.filter(one => !loses(one)), stays = byCost.find(loses), dearest = byCost[0], loudest = byLate[0]
  const missed = fuel => worth.filter(one => late(one, fuel) > 0)
  const gain = (fuel, extra) => (T.tanker - fuel) / 24 * (sum(worth, one => one.day) + extra) - T.trip

  const week = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
  const dayOf = t => week[(Math.floor((t + 8) / 24) % 7 + 7) % 7]
  const hourOf = t => {
    const minutes = Math.round((t + 176) % 24 * 60)
    return `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`
  }
  const when = t => `${t > 0 && t < 16 ? 'tonight' : dayOf(t)} at ${hourOf(t)}`
  const span = hours => hours < 36 ? count(Math.max(1, Math.round(hours)), 'hour') : `${(hours / 24).toFixed(1)} days`
  const whole = centi => num(Math.abs(centi) / 100)
  const capital = text => text[0].toUpperCase() + text.slice(1)
  const crew = `${G.word(T.ships)} ships`

  const first = -63, last = 121.5
  const ease = t => t * t * (3 - 2 * t)
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const flat = t => t

  const looks = {
    tall: { from: 0, scale: 0.000152, pitch: 140, even: 42, above: 56, gap: 40, deep: 72, size: 16, small: 14, loud: 24, pole: 30, flag: 16 },
    medium: { from: 118, scale: 0.000131, pitch: 120, even: 50, above: 46, gap: 40, deep: 66, size: 17, small: 15, loud: 28, pole: 40, flag: 22 },
    wide: { from: 140, scale: 0.000131, pitch: 120, even: 50, above: 46, gap: 40, deep: 66, size: 18, small: 15, loud: 38, pole: 40, flag: 22 },
  }
  const plan = ({ w, wide }) => {
    const tall = w < 640, look = looks[tall ? 'tall' : wide ? 'wide' : 'medium'], px = (w - look.from) / (last - first)
    const lanes = Object.fromEntries(byLate.map((one, i) => [one.id, [{ y: 20 + look.pitch * (i + 1), high: look.even }]]))
    let y = 22
    for (const one of byCost) {
      const high = one.day * look.scale
      y += loses(one) ? look.gap : look.above + high
      lanes[one.id].push({ y, high })
    }
    const foot = y - stays.day * look.scale, base = foot + look.deep, crown = lanes[dearest.id][1]
    return { ...look, tall, wide, w, px, X: t => look.from + (t - first) * px, lanes, foot, base, top: crown.y - crown.high - 8, h: base + 36 }
  }

  const turns = { outer: [0, 0.68], freight: [0.16, 0.8], guests: [0.3, 1] }
  const stage = (one, step) => {
    const [from, to] = turns[one.id]
    return { swap: ease(part(step, from, to)), landed: part(step, Math.min(0.88, to), Math.min(1, to + 0.12)), cause: part(step, 1, 2), send: part(step, 2, 3) }
  }
  const laneOf = (p, one, { swap }) => {
    const [a, b] = p.lanes[one.id]
    return { y: lerp(a.y, b.y, swap), high: lerp(a.high, b.high, swap) }
  }
  const card = (p, { swap }, { y, high }) => {
    const top = Math.min(y, y - high) - (p.tall ? lerp(54, 28, swap) : lerp(46, 6, swap))
    return swap > 0 && swap < 1 && G.box(0, top, p.w, Math.max(y, y - high) + 2 - top, { fill: 'ground' })
  }

  const docked = (one, s, at) => loses(one) ? at.send * (1 - s.all) : 0
  const restart = (one, s) => loses(one) && s.all === 0 ? T.tanker : s.fuel
  const flown = (one, clock) => range(one.done).filter(k => T.dry - (one.done - k - 1) * one.hours <= clock + 0.01)

  const bars = (p, one, from, picks, { y, high }) => {
    const pitch = one.hours * p.px, wide = pitch - (p.tall ? -0.1 : Math.min(1.3, pitch * 0.3)), top = Math.min(y, y - high)
    return picks.map(k => `M${p.X(from + k * one.hours).toFixed(1)} ${top.toFixed(1)}h${wide.toFixed(1)}v${Math.abs(high).toFixed(1)}h${(-wide).toFixed(1)}z`).join('')
  }
  const loads = (p, one, s, at, lane) => {
    const { y, high } = lane, tone = high < 0 ? 'short' : 'trade', off = docked(one, s, at), from = restart(one, s), end = ready(one, from)
    const counted = flown(one, s.clock), next = range(one.left).filter(k => from + (k + 1) * one.hours <= s.clock + 0.01)
    const told = one === (p.tall ? dearest : stays) && part(s.clock, 110, last) * (1 - part(at.send, 0, 0.3)) * Math.abs(1 - 2 * at.swap)
    return [
      G.rule(p.from, y, lerp(Math.min(p.w, p.X(Math.max(one.due, end)) + 8), p.X(T.dry), off), y, { tone: 'ink', size: 1.5 }),
      G.shape(bars(p, one, T.dry - one.done * one.hours, counted, lane), { fill: tone, fade: 1 - 0.7 * off }),
      off < 1 && G.shape(bars(p, one, from, next, lane), { fill: tone, fade: 0.38 * (1 - part(off, 0, 0.45)) }),
      off < 1 && next.length > 0 && G.box(p.X(from), Math.min(y, y - high), next.length * one.hours * p.px, Math.abs(high), { fill: 'none', line: tone, size: 1.5, fade: 1 - part(off, 0, 0.45) }),
      p.tall && counted.length === one.done && at.swap < 0.3 && G.text(p.X(T.dry - one.done * one.hours / 2), y - high / 2, `${one.done} of ${one.all}`, { size: p.small, weight: 700, at: 'middle', mid: true, tone: 'ground', fade: 1 - part(at.swap, 0, 0.3) }),
      told > 0 && G.text(p.tall ? p.X(from) + 14 : p.X(end) + 12, y - high / 2, 'projected', { size: p.small, tone: p.tall ? 'ink' : 'soft', mid: true, fade: told }),
    ]
  }

  const alarm = (p, one, s, at, { y, high }) => {
    const over = Math.max(0, Math.min(ready(one, T.tanker), s.clock) - one.due), size = Math.abs(high)
    const poses = [
      [p.X(one.due), y - size - 17, over * p.px, 9],
      [p.X(0), Math.min(y, y - high), s.fuel * p.px, size],
      [p.X(T.dry), p.base - 10, (s.fuel - T.dry) * p.px, 10],
    ]
    const [x, top, w, deep] = poses[0].map((v, i) => lerp(lerp(v, poses[1][i], at.swap), poses[2][i], loses(one) ? 0 : ease(at.cause)))
    const amount = `${whole(one.day)} cr`, middle = [x + w / 2, top + deep / 2], told = at.landed * (1 - part(at.cause, 0, 0.25))
    const letters = (text, most) => ({ size: Math.min(most, (w - 14) / G.width(text, 1, 800)), weight: 800, at: 'middle', mid: true, fade: told })
    if (!loses(one)) {
      const said = `${p.tall ? '' : 'costs '}${amount} a day`
      return [G.box(x, top, w, deep, { fill: 'short' }), told > 0 && G.text(...middle, said, { tone: 'ground', ...letters(said, clamp(deep * 0.4, 17, 30)) })]
    }
    const said = p.tall ? `saves\n${amount}\na day` : `saves ${amount} a day`
    return [
      G.box(x, top, w, deep, { fill: 'short', fade: 1 - part(at.swap, 0.15, 0.6) }),
      at.swap > 0.4 && at.cause < 1 && G.box(x + 1, top + 1, w - 2, deep - 2, { fill: 'none', line: 'soft', fade: part(at.swap, 0.4, 1) * (1 - part(at.cause, 0, 0.4)) }),
      told > 0 && G.text(...middle, said, letters(p.tall ? amount : said, p.wide ? 24 : 18)),
    ]
  }

  const verdict = (p, one, s, at, { y, high }) => {
    const again = loses(one) ? 0 : part(at.send, 0, 0.3), fade = Math.max(1 - part(at.swap, 0, 0.18), again)
    if (fade <= 0) return null
    const x = p.X(one.due), top = y - Math.abs(high), over = Math.min(ready(one, s.fuel), s.clock) - one.due
    const size = over > 0 ? Math.max(p.small + 1, p.loud * over / late(loudest, T.tanker)) : p.size, spot = [p.tall ? p.w : x + 28, top - (p.tall ? 37 : 20 + size * 0.22)]
    const look = { size, weight: 800, at: p.tall ? 'end' : 'start', halo: again > 0 }
    return G.group([
      again > 0 && G.box(x, top - 17, over * p.px, 9, { fill: 'short' }),
      G.rule(x, y, x, top - p.pole, { tone: 'ink', size: 2.5 }),
      G.icon('flag', x + p.flag * 0.28, top - p.pole + p.flag * 0.417, p.flag),
      one === loudest && G.text(x + 10, y - 10, 'due tonight', { size: p.small, weight: 600, fade: part(s.clock, -3, 0) }),
      over > 0 && G.text(...spot, `${span(over)} late`, { ...look, tone: 'short' }),
      again > 0 && over <= 0 && G.text(...spot, 'on time', { ...look, fade: at.send === 1 ? 1 : part(-over, 0, 1.5) }),
    ], { fade })
  }

  const label = (p, one, s, at, { y, high }) => {
    const wide = G.width(one.name, p.size, 800), off = docked(one, s, at), up = loses(one) ? 1 : 1 - part(at.send, 0, 0.6)
    const top = p.tall ? y - Math.max(0, high) - lerp(37, 13, at.swap * up) : lerp(y - 28, y - high / 2 + 6, at.swap)
    const quiet = Math.max(at.landed * (1 - part(at.send, 0, 0.3)), loses(one) ? at.send * part(s.all, 0.5, 1) : 0)
    const aside = [p.tall ? p.w : 0, p.tall ? top : top + 22], look = { size: p.small, at: p.tall ? 'end' : 'start', halo: true }
    return G.group([
      G.text(0, top, one.name, { size: p.size, weight: 800, halo: true }),
      G.rule(0, top + 4, wide, top + 4, { tone: 'trade', size: 2 }),
      !p.tall && at.swap < 0.3 && G.text(0, top + 22, `${flown(one, s.clock).length} of ${one.all} loads`, { size: p.small, fade: 1 - part(at.swap, 0, 0.3) }),
      quiet > 0 && G.text(...aside, `${span(late(one, restart(one, s)))} late`, { ...look, tone: 'soft', fade: quiet }),
      off > 0.5 && G.text(...aside, `stays in the dock,\nowes ${one.left} loads`, { ...look, weight: 600, fade: part(off, 0.5, 1) }),
      G.box(-4, top - 22, p.tall ? 84 : 124, 44, { fill: 'transparent', tap: `open:${one.id}`, label: `Open ${one.name}` }),
    ], { k: `name-${one.id}` })
  }

  const axis = (p, s) => {
    const now = Math.min(s.clock, 0), x = p.X(now)
    const said = now < 0 ? `${dayOf(now).slice(0, 3)} ${hourOf(Math.floor(now))}` : p.wide ? `Now, ${dayOf(0)} ${hourOf(0)}` : 'Now', half = G.width(said, 15, 800) / 2
    const spot = Math.max(x, half), clear = (at, room) => Math.abs(at - spot) > half + room && at + room < p.w
    const days = range(8).map(i => i * 24 - 44).filter(t => clear(p.X(t), 17))
    return [
      range(7).map(i => p.X(i * 24 - 32)).filter(at => clear(at, 8)).map(at => G.rule(at, 3, at, 18, { tone: 'rule', size: 1.5 })),
      days.map(t => G.text(p.X(t), 15, dayOf(t).slice(0, 3), { size: 14, tone: 'soft', at: 'middle' })),
      G.text(spot, 15, said, { size: 15, weight: 800, at: 'middle' }),
      G.rule(x, 22, x, p.foot, { tone: 'ink', size: 3 }),
    ]
  }

  const bill = (p, s) => {
    const value = gain(s.fuel, s.all * stays.day), said = cr(G.snap(value, 100), { sign: true }), size = p.tall ? Math.min(36, p.w / 11) : p.wide ? 62 : 44
    const y = p.lanes[stays.id][1].y + 86
    return { value, said, size, y, left: p.w - G.width(said, size, 800) - 12, over: y - size * 0.82, under: y + (p.tall ? 46 : 38) }
  }

  const level = t => sum(T.promises, one => one.fuel * clamp((T.dry - t) / one.hours, 0, one.done))
  const tank = (p, s, at) => {
    if (at.cause <= 0) return null
    const full = level(first), dry = p.X(T.dry), back = p.X(s.fuel), rise = lerp(p.base, p.top, part(at.cause, 0.4, 1))
    const { left, over, under } = bill(p, s), pipe = at.send === 1 && back > left ? [[p.base, under], [over, rise]] : [[p.base, rise]]
    const edge = range(40).map(i => lerp(first, T.dry, i / 39)).map(t => `L${p.X(t).toFixed(1)} ${(p.base - level(t) / full * 46).toFixed(1)}`).join('')
    return G.group([
      G.shape(`M${p.X(first)} ${p.base}${edge}Z`, { fill: 'goods', line: 'goods-edge', size: 1.5 }),
      G.rule(p.from, p.base, p.w, p.base, { tone: 'ink', size: 1.5 }),
      G.rule(dry, p.base, dry, rise, { tone: 'goods-edge', size: 3 }),
      pipe.map(([from, to]) => G.track([[back, from], [back, to]], { tone: 'goods-edge', size: 7, style: 'planned', cap: 'butt' })),
      p.tall ? G.text(0, p.base - 54, 'Borealis fuel', { size: p.small, weight: 700 }) : [G.text(0, p.base - 24, 'Borealis', { size: p.size, weight: 800 }), G.text(0, p.base - 3, 'fuel tank', { size: p.small })],
      G.text(dry + 9, p.base - 20, [`Dry since ${dayOf(T.dry)} ${hourOf(T.dry)}`, `Dry since ${dayOf(T.dry)}`], { size: p.tall ? 16 : 22, weight: 800, tone: 'short', room: back - dry - 14, fade: part(at.cause, 0.93, 1) * (1 - part(at.send, 0, 0.3)) }),
    ], { fade: part(at.cause, 0.2, 0.7), k: 'tank' })
  }

  const hole = (p, s, at) => at.cause > 0 && G.box(p.X(T.dry), p.top, (s.fuel - T.dry) * p.px, p.base - p.top, { fill: 'zone', fade: part(at.cause, 0.3, 0.9), k: 'hole' })

  const arrival = (p, s, at) => {
    if (at.cause <= 0) return null
    const x = p.X(s.fuel), size = p.size - 1, sent = `${p.tall ? 'Fuel' : `${capital(crew)} bring fuel`} ${when(Math.round(s.fuel))}`
    const said = at.send > 0.5 ? sent : `Next tanker ${when(T.tanker)}`, half = G.width(said, size, 700) / 2
    return G.group([
      G.text(clamp(x, half, p.w - half), p.base + lerp(22, 32, at.send), said, { size, weight: 700, at: 'middle', fade: part(at.cause, 0.85, 1) * Math.abs(1 - 2 * at.send) }),
      at.send === 1 && G.knob(x, p.base - 5, { r: 16, grab: 'fuel', label: 'Fuel arrives', said: when(Math.round(s.fuel)), now: Math.round(s.fuel), low: T.fetched, high: T.tanker }),
    ], { k: 'arrival' })
  }

  const total = (p, s, at) => {
    if (at.send <= 0.7) return null
    const { value, said, size, y } = bill(p, s), note = value < 0 ? ['projected,', 'worse than waiting'] : ['projected gain', 'over waiting']
    return G.group([
      G.text(p.w, y, said, { size, weight: 800, at: 'end', tone: value < 0 ? 'short' : 'build', halo: true }),
      G.text(p.w, y + (p.tall ? 22 : 28), note.join(p.tall ? '\n' : ' '), { size: p.tall ? 14 : p.size - 1, weight: 600, at: 'end', halo: true }),
    ], { fade: part(at.send, 0.7, 1), k: 'total' })
  }

  const rest = (p, at) => at.cause < 0.2 && G.text(0, p.foot + 34, `${G.list(T.calm)} are on time. ${T.owed.by}’s ${cr(T.owed.amount)} was due on ${T.owed.due}.`, { size: p.small, tone: 'soft', wrap: p.w, fade: 1 - at.cause * 5 })

  const move = (now, fuel) => ({ fuel: clamp(fuel, T.fetched, T.tanker), all: 0 })

  G.figure('today', {
    claim: 'The loudest alarm can wait. The quietest costs the most',
    rule: ['1007', '1005', '504'],
    chip: () => ({ state: 'short', figure: count(missed(T.tanker).length, 'job'), word: 'late and worth fixing' }),
    state: { step: 0, fuel: T.fetched, all: 0, clock: last },
    rest: { step: 3 },
    enter: () => G.walk(2, 3, 2200),
    order: () => ({ does: 'Send fuel to Borealis tonight', why: `Its tank is dry, and ${G.list(worth.map(one => one.name))} wait.`, gain: gain(T.fetched, 0), each: 'once', sure: true }),
    pick: {
      step: (now, step) => {
        const way = Math.sign(step - now.step), many = Math.max(1, Math.abs(step - now.step))
        return range(many).map(i => {
          const to = now.step + way * (i + 1)
          return { set: { step: to, fuel: to === 3 ? T.fetched : now.fuel, all: 0, clock: last }, ms: many > 1 ? 1100 : 1800, ease: Math.max(to, to - way) === 3 ? ease : flat }
        })
      },
      all: (now, on) => ({ set: { all: on ? 1 : 0, fuel: T.fetched }, ms: 1100 }),
    },
    tap: { open: (now, id) => { location.hash = `job-${id}` } },
    grab: { fuel: (now, { x }, arg, v) => move(now, Math.round((x - plan(v).from) / plan(v).px + first)) },
    nudge: { fuel: (now, { by }) => move(now, now.fuel + by) },
    draw(state, v) {
      const all = { cause: part(state.step, 1, 2), send: part(state.step, 2, 3) }
      const p = plan(v), s = { ...state, fuel: lerp(T.tanker, state.fuel, all.send) }
      const travels = s.step > 0 && s.step < 1
      const rows = T.promises.map(one => {
        const at = stage(one, s.step), lane = laneOf(p, one, at)
        const marks = G.group([label(p, one, s, at, lane), alarm(p, one, s, at, lane), verdict(p, one, s, at, lane)], { k: `marks-${one.id}` })
        return { under: G.group([card(p, at, lane), loads(p, one, s, at, lane), travels && marks], { k: `lane-${one.id}` }), over: !travels && marks }
      })
      return { h: p.h, body: [
        hole(p, s, all), rest(p, all), rows.map(row => row.under), tank(p, s, all), axis(p, s), rows.map(row => row.over), total(p, s, all), arrival(p, s, all),
      ] }
    },
    controls: s => [
      { kind: 'steps', key: 'step', label: 'From alarm to order', names: ['How late', 'What waiting costs', 'What stops them', 'Send fuel'] },
      s.step === 3 && { kind: 'switch', key: 'all', label: `Fuel ${stays.name} too` },
    ],
    say: (s, v) => {
      const names = G.list(worth.map(one => one.name))
      if (s.step === 0) return `${v.w < 640 ? 'Each flag is a promise' : 'Each bar is one load, each flag a promise'}. If nobody acts, all three jobs finish late, and ${loudest.name} is the worst.`
      if (s.step === 1) return `Height is credits a day, at last week’s pace. ${stays.name} loses money when it flies, so for it every day in the dock is money saved.`
      if (s.step === 2) return `All three stopped at the same hour, ${dayOf(T.dry)} ${hourOf(T.dry)}, when the tank at Borealis ran dry. The next tanker comes on ${when(T.tanker)}.`
      if (s.all) return `Last week ${stays.name} lost ${G.word(jobs.outer.lost.length)} ships and more money than ${names} earned together. If that goes on, fueling all three is worse than waiting.`
      if (s.fuel === T.fetched) return `Of the ${jobs.idle.ships} ships without a job, ${G.word(T.ships)} can go now. ${names} finish on time, projected. ${stays.name} stays in the dock on purpose.`
      const behind = missed(s.fuel)
      const kept = behind.length === 0 ? 'both still finish on time' : `${G.list(behind.map(one => one.name))} ${behind.length > 1 ? 'finish' : 'finishes'} late`
      return `With fuel ${s.fuel < 16 ? '' : 'on '}${when(s.fuel)}, ${kept}. Every hour of waiting costs ${whole(sum(worth, one => one.day) / 24)} cr.`
    },
    sign: s => {
      if (s.step === 0) return { state: 'unknown', word: `${loudest.name} first?`, note: 'It is the latest. That is all a status board knows.' }
      if (s.step === 1) return { state: 'short', word: `${dearest.name} first`, figure: `${whole(dearest.day)} cr`, note: 'Lost every day it stands still.' }
      if (s.step === 2) return { state: 'short', word: 'One dry tank', figure: `${(T.tanker - T.dry) / 24} days`, note: 'Three alarms, one cause.' }
      const value = gain(s.fuel, s.all * stays.day), figure = cr(G.snap(value, 100), { sign: true })
      const word = s.all ? 'Leave it docked' : [`Send ${crew}`, 'One job is late', 'Two jobs are late'][missed(s.fuel).length]
      return { state: s.all || missed(s.fuel).length ? 'short' : 'funded', word, figure, note: `Projected, after ${cr(T.trip)} of fuel for the trip.` }
    },
    table: s => {
      const hours = t => `${dayOf(t).slice(0, 3)} ${hourOf(t)}`, sent = s.step === 3 ? s.fuel : T.fetched
      const exact = one => { const all = Math.round(Math.abs(one)); return [all >= 24 && count(Math.floor(all / 24), 'day'), all % 24 && count(all % 24, 'hour')].filter(Boolean).join(' ') }
      const behind = (one, fuel) => `${exact(late(one, fuel))} ${late(one, fuel) > 0 ? 'late' : 'early'}`
      const each = (name, tell) => [name, ...byCost.map(tell)], one = (name, value) => [name, value, '', '']
      return {
        head: ['', ...byCost.map(one => one.name)],
        rows: [
          each('Loads promised', one => one.all), each('Loads done', one => one.done), each('Due', one => hours(one.due)),
          each('Loads a day, last week', one => (24 / one.hours).toFixed(2)), each('A day of flying brings', one => cr(one.day)), each('The same if no ship is lost', one => cr(one.spared)),
          each(`Ready with the tanker on ${hours(T.tanker)}`, one => hours(ready(one, T.tanker))), each('Against the promise', one => behind(one, T.tanker)),
          each(`Ready with fuel on ${hours(sent)}`, one => hours(ready(one, sent))), each('Against the promise', one => behind(one, sent)),
          each('Fuel this much sooner brings', one => cr(Math.round((T.tanker - sent) / 24 * one.day))),
          one('The extra trip burns', cr(T.trip)), one(`Gain with ${G.list(worth.map(one => one.name))} fueled`, cr(Math.round(gain(sent, 0)))), one('Gain with all three fueled', cr(Math.round(gain(sent, stays.day)))), one('The same if no ship is lost', cr(Math.round(gain(sent, stays.spared)))),
          one(G.list(T.calm), 'on time'), one(`${T.owed.by} owes, due ${T.owed.due}`, cr(T.owed.amount)), one(`Owed to ${T.owing.to}, due ${T.owing.due}`, cr(T.owing.amount)),
        ],
      }
    },
  })
}
