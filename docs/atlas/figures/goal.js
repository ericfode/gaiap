{
  const { G } = globalThis
  const { cr, num, count, word, clamp, range, sum, lantern: L } = G

  const { goal, wallet, room, close, pushed, result: pace } = L
  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))
  const sent = sum(room, spot => spot.ships), more = sum(room.filter(spot => spot.job === 'exchange'), spot => spot.ships)
  const works = -G.steps(jobs.exchange).find(step => step.name === 'Works').total

  L.future = { seed: 878, futures: 400, pool: 1000, weeks: 31, works: { now: works, then: works * (1 + more / jobs.exchange.ships) } }

  const { seed: first, futures, pool: size, weeks } = L.future
  const free = wallet.laps.reduce((sums, lap) => [...sums, sums.at(-1) + lap], [wallet.opening - wallet.floor])
  const past = wallet.laps.length, today = free[past], ship = jobs.guard.lost[0].value, price = goal.price, straight = (price - today) / pace
  const mondays = wallet.laps.map((lap, i) => ({ week: i + 1 - past, money: free[i + 1], pace: lap }))

  const flat = t => t
  const ease = t => t * t * (3 - 2 * t)
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const once = make => {
    let kept
    return () => kept ??= make()
  }

  const dice = seed => n => {
    seed ^= seed << 13
    seed ^= seed >>> 17
    seed ^= seed << 5
    return (seed >>> 1) / 2 ** 31 * n | 0
  }
  const crews = () => {
    const ends = Object.fromEntries(L.jobs.filter(job => job.trips).map(job => [job.id, G.trips(job).map(trip => trip.end - (trip.lost?.value ?? 0)).toSorted((a, b) => a - b)]))
    const crew = (id, trips, less, part) => ({ ends: ends[id].map(end => end - less), lost: jobs[id].lost.length, trips, ...part })
    return [
      ...Object.keys(ends).map(id => crew(id, jobs[id].trips, 0, { now: 1, close: close.includes(id) ? -1 : 0, move: 0 })),
      ...room.map(({ job: id, ships, each }) => {
        const job = jobs[id], per = job.trips / job.ships
        return crew(id, ships * per, job.net / job.trips - each / per, { now: 0, close: 0, move: 1 })
      }),
    ]
  }
  const fly = (all, pick) => {
    const week = { now: -L.unexplained, close: 0, move: 0, lost: 0 }
    for (const crew of all) {
      let money = 0, gone = 0
      for (let n = 0; n < crew.trips; n++) {
        const trip = pick(crew.ends.length)
        money += crew.ends[trip]
        if (trip < crew.lost) gone++
      }
      for (const key of ['now', 'close', 'move']) week[key] += crew[key] * money
      week.lost += crew.now * gone
    }
    return week
  }
  G.futures = once(() => {
    const pick = dice(first), all = crews(), pool = range(size).map(() => fly(all, pick))
    const add = (path, key, from) => path.reduce((sums, week) => [...sums, sums.at(-1) + Math.round(week[key])], [from])
    return range(futures).map(() => {
      const path = range(weeks).map(() => pool[pick(size)])
      return { now: add(path, 'now', today), close: add(path, 'close', 0), move: add(path, 'move', 0), lost: add(path, 'lost', 0) }
    })
  })

  const cross = money => {
    const k = money.findIndex(x => x >= price)
    return k < 0 ? Infinity : k - 1 + (price - money[k - 1]) / (money[k] - money[k - 1])
  }
  const inWeek = t => Math.min(weeks, Math.ceil(t))
  const by = (times, share) => inWeek(times.toSorted((a, b) => a - b)[Math.round(share * futures) - 1])
  const there = (times, week) => times.filter(t => t <= week).length
  const pays = moved => lerp(L.future.works.now, L.future.works.then, moved)
  const cases = [[0, 0], [1, 0], [0, 1], [1, 1]]
  const read = once(() => {
    const all = G.futures(), times = cases.map(([shut, moved]) => all.map(f => cross(f.now.map((x, k) => x + shut * f.close[k] + moved * f.move[k]))))
    const [now] = times, low = by(now, 0.1), high = by(now, 0.9)
    const lost = wanted => {
      const rates = all.map((f, i) => [inWeek(now[i]), f.lost]).filter(([week]) => wanted(week)).map(([week, lost]) => lost[week] / week)
      return Math.round(sum(rates) / rates.length)
    }
    return { times, middle: times.map(list => by(list, 0.5)), low, high, few: lost(week => week <= low), many: lost(week => week >= high), order: range(futures).toSorted((a, b) => now[a] - now[b] || a - b) }
  })
  const caseOf = s => cases.findIndex(([shut, moved]) => shut === Math.round(s.close) && moved === Math.round(s.move))
  const answer = s => {
    const week = read().middle[caseOf(s)], saves = pays(Math.round(s.move))
    return { week, saves, back: Math.ceil(price / saves) }
  }

  const whole = centi => cr(G.snap(centi, 100))
  const names = ids => G.list(ids.map(id => jobs[id].name)).replace(' and ', ' and\u00a0')
  const orders = { close: { does: `Close ${names(close)}`, short: `Close ${word(close.length)} jobs`, worth: -sum(close, id => jobs[id].net) }, move: { does: `Move ${sent} ships`, short: `Move ${sent} ships`, worth: sum(room, spot => spot.ships * spot.each) } }

  const layout = v => {
    const tall = v.w < 740, long = tall ? 9.9 : v.w / (past + weeks), top = tall ? 104 : 0, tower = tall ? 130 : 134
    const across = Math.floor(Math.sqrt(futures * long * 0.94 / tower)), pitch = tower * across / futures
    const empty = tall ? 0 : 378, full = tall ? v.w - tower - 8 : 150, unit = (full - empty) / (price + wallet.floor)
    const T = week => top + (week + past) * long, M = money => empty + (money + wallet.floor) * unit
    return {
      tall, wide: v.wide, w: v.w, h: tall ? T(weeks) + 26 : 402, pitch, across, zero: M(0), T, M, line: M(price), crest: tall ? 11 : full - tower - 3,
      left: tall ? 0 : T(4) + 20, right: tall ? 0 : T(inWeek(straight)) + 16, big: tall ? 40 : v.wide ? 60 : 44, note: v.wide ? 18 : tall ? 15 : 16,
      at: (week, money) => tall ? [M(money), T(week)] : [T(week), M(money)],
      shelf: (along, away) => tall ? [M(price) + away, along] : [along, M(price) - away],
    }
  }

  const drawn = points => points.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join('')
  const grains = (p, points, o) => G.shape(points.map(([x, y]) => `M${(x - 0.01).toFixed(1)} ${y.toFixed(1)}h.01`).join(''), { size: p.pitch * 0.84, ...o })

  const weekly = [[0, 'now'], [10, 'week 10'], [20, 'week 20'], [30, 'week 30']]
  const beside = (p, y) => {
    const near = weekly.map(([week]) => p.T(week)).find(mark => Math.abs(mark - y) < 19)
    return near == null ? y : near + (y < near ? -19 : 19)
  }

  const ground = (p, s) => {
    const look = { size: 14 }, clear = week => week === 10 ? 1 - part(s.step, 0.6, 0.8) + part(s.step, 1.3, 1.5) : 1
    return G.group([
      G.shape(drawn([p.at(-past, -wallet.floor), p.at(weeks, -wallet.floor), p.at(weeks, 0), p.at(-past, 0)]), { fill: 'zone' }),
      G.rule(...p.at(-past, 0), ...p.at(weeks, 0), { tone: 'ink', size: 2 }),
      p.tall ? [
        G.text(4, p.T(weeks) - 25, 'for\nbills', { ...look, tone: 'soft' }),
        G.group([
          G.text(p.zero, p.T(-past) - 9, 'money', { size: 14, weight: 700 }), G.arrow([[p.zero + 48, p.T(-past) - 14], [p.zero + 76, p.T(-past) - 14]], { size: 2.5 }),
          G.text(p.w, p.T(0) + 23, 'weeks', { size: 14, weight: 700, at: 'end' }), G.arrow([[p.w - 7, p.T(0) + 31], [p.w - 7, p.T(0) + 56]], { size: 2.5 }),
        ], { fade: 1 - part(s.step, 0, 0.1) }),
        weekly.slice(0, 3).map(([week, name]) => G.text(p.w, p.T(week), name, { ...look, at: 'end', mid: true, fade: clear(week) })),
      ] : [
        G.text(10, p.zero + 23, `${cr(wallet.floor)} kept for next week’s bills`, { size: 16, weight: 600, tone: 'soft', mid: true }),
        G.text(0, p.h - 5, `${past} weeks ago`, look),
        weekly.map(([week, name]) => G.text(Math.min(p.T(week), p.w - G.width(name, 14) / 2), p.h - 5, name, { ...look, at: 'middle' })),
      ],
    ], { k: 'ground' })
  }

  const saved = (p, s) => {
    const [x, y] = p.at(0, today), said = `${num(today / 100)} saved so far`, short = `${num(today / 100)} saved`
    return G.group([
      G.shape(drawn(free.map((money, k) => p.at(k - past, money))), { line: 'ink', size: 4, cap: 'butt' }),
      s.step < 0.1 && G.rule(x, y, ...p.at(0, price), { tone: 'ink', size: 2, dash: '2 6', fade: 1 - s.step * 10 }),
      G.stop(x, y, { r: 7, size: 4 }),
      p.tall ? G.text(x + 13, y - 28, [`${short}\nso far`, `${num(today / 100)}\nsaved so far`], { size: 15, weight: 700, halo: true, room: p.line - x - 21 }) : G.text(x - 12, y - 14, [said, short, num(today / 100)], { size: 16, weight: 700, at: 'end', room: x - 12 }),
    ], { k: 'saved' })
  }

  const target = p => {
    const { line, tall } = p, size = p.wide ? 18 : 16, left = tall && p.w - line < 130, at = left ? 'end' : 'start'
    const x = tall ? line + (left ? -10 : 10) : 0, y = tall ? p.T(-past) + 12 : line - 32
    return G.group([
      G.rule(...p.at(-past, price), ...p.at(tall ? weeks + 1 : weeks, price), { tone: 'ink', size: 2.5 }),
      G.text(x, y, goal.name, { size, weight: 800, at }),
      G.text(x, y + size + 3, whole(price), { size, weight: 600, at }),
    ], { k: 'target' })
  }

  const onward = (p, { week, money, pace }, to) => {
    const end = Math.min(week + (to - money) / pace, weeks)
    return drawn([p.at(week, money), p.at(end, money + pace * (end - week))])
  }

  const guesses = (p, s, guess) => {
    const seen = 1 - part(s.step, 1, 1.25)
    if (!s.step || !seen) return null
    const old = mondays.slice(0, -1).filter(monday => monday.week < guess.week)
    const asked = old.slice(-2).map(({ week, money, pace }) => ({ ago: week === -1 ? 'a week ago' : `${-week} weeks ago`, t: week + (price - money) / pace })).filter(({ t }) => t < weeks - 2)
    return G.group([
      old.map(monday => G.shape(onward(p, monday, price), { line: 'soft', size: 1.5, fade: 0.6 })),
      G.shape(onward(p, guess, price - 500000), { line: 'trade', size: 5, cap: 'butt', fade: 0.45 * part(s.step, 0, 0.1) }),
      G.group(asked.map(({ ago, t }) => G.text(...p.shelf(p.tall ? beside(p, p.T(t)) : p.T(t), 9), p.tall ? `said ${ago}` : ago, { size: 14, tone: 'soft', at: p.tall ? 'start' : 'middle', mid: p.tall, room: p.tall ? 999 : p.T(3.4) - p.T(0) })), { fade: part(s.step, 0.9, 1) }),
    ], { fade: seen, k: 'guesses' })
  }

  const sheaf = (p, luck, shut, moved) => {
    const lanes = range(20).map(() => [])
    const times = G.futures().map((f, i) => {
      const money = f.now.map((x, k) => lerp(today + pace * k, x, luck) + shut * f.close[k] + moved * f.move[k]), t = cross(money)
      const points = money.slice(0, t === Infinity ? weeks + 1 : Math.ceil(t)).map((x, k) => p.at(k, x))
      lanes[i % lanes.length].push(drawn(t === Infinity ? points : [...points, p.at(t, price)]))
      return t
    })
    return { times, body: G.group(lanes.map((lines, i) => G.shape(lines.join(''), { line: 'trade', size: 1, fade: lerp(0.17, 0.11, Math.max(shut, moved)), k: `lane-${i}` })), { k: 'sheaf' }) }
  }

  const seats = (p, times) => {
    const used = Array(weeks + 1).fill(0), all = []
    for (const i of read().order) {
      const week = inWeek(times[i]), n = used[week]++
      all[i] = p.shelf(p.T(week - 0.5) + p.pitch * (n % p.across - (p.across - 1) / 2), 3 + p.pitch * (Math.floor(n / p.across) + 0.5))
    }
    return all
  }
  const mixed = (shut, moved) => cases.map(([a, b]) => (a ? shut : 1 - shut) * (b ? moved : 1 - moved))
  const between = (p, shut, moved) => {
    const all = mixed(shut, moved).map((share, n) => share > 0 && [share, seats(p, read().times[n])]).filter(Boolean)
    return range(futures).map(i => all.reduce(([x, y], [share, spots]) => [x + share * spots[i][0], y + share * spots[i][1]], [0, 0]))
  }

  const heap = (p, s, guess, shut, moved) => {
    const hit = guess.week + (price - guess.money) / guess.pace
    if (!s.step || hit > weeks) return null
    const rise = ease(part(s.step, 0.82, 1)), fall = part(s.step, 1, 2), spot = p.shelf(p.T(hit), 4)
    const tower = seats(p, range(futures).map(() => straight)), spread = seats(p, read().times[0])
    const [from, to, along, away] = s.step <= 1 ? [tower.map(() => spot), tower, rise, rise] : [tower, spread, ease(part(fall, 0.12, 1)), ease(part(fall, 0, 0.42))]
    const [tx, ty] = p.tall ? [away, along] : [along, away]
    return G.group([
      s.step > 2 && grains(p, spread, { line: 'soft', fade: 0.32 * Math.max(shut, moved), k: 'before' }),
      grains(p, s.step > 2 ? between(p, shut, moved) : from.map(([x, y], i) => [lerp(x, to[i][0], tx), lerp(y, to[i][1], ty)]), { line: 'build', fade: 0.7, k: 'arrivals' }),
      s.step < 1 && G.dot(...spot, 6, { fill: 'build', fade: 1 - part(s.step, 0.82, 0.95) }),
    ], { k: 'heap' })
  }

  const luckTells = (p, s) => {
    const fade = part(s.step, 1.75, 2) * (1 - part(s.step, 2, 2.2)), r = read()
    if (!fade) return null
    const from = p.T(r.low - 1), to = p.T(r.high), away = p.tall ? 26 : 30, look = { size: p.tall ? 14 : 15, weight: 600 }
    const tell = (n, x, week, at) => {
      const ships = `lose ${count(n, 'ship')}`
      return p.tall ? G.text(p.line + away + 14, p.T(week), `${ships}\na week`, { ...look, mid: true })
        : G.text(x, p.line - away - 14, [`${ships} a week`, `lose ${n} a week`], { ...look, at, room: (to - from) / 2 - 8 })
    }
    return G.group([
      G.shape(drawn([p.shelf(from, away), p.shelf(from, away + 6), p.shelf(to, away + 6), p.shelf(to, away)]), { line: 'ink', size: 2, cap: 'butt' }),
      tell(r.few, from, r.low, 'start'), tell(r.many, to, r.high - 1.5, 'end'),
    ], { fade, k: 'luck' })
  }

  const payback = (p, s, week, saves) => {
    const long = part(s.step, 2.62, 3)
    if (!long) return null
    const end = Math.min(week + price / saves * long, weeks), points = [p.at(week, 0), p.at(end, (end - week) * saves)], done = week + price / saves <= weeks
    const label = week + 9, [x, y] = p.at(label, (label - week) * saves), fade = part(s.step, 2.85, 3), said = `it saves ${cr(G.snap(saves, 100))} a week`, look = { size: 16, weight: 600 }
    return G.group([
      G.rule(...p.at(week, price), ...p.at(week, 0), { tone: 'ink', size: 2, dash: '2 6', fade: part(s.step, 2.5, 2.65) }),
      G.shape(drawn(points), { line: 'build', size: 8, cap: 'butt' }),
      G.shape(drawn(points), { line: 'ground', size: 4, cap: 'butt' }),
      G.stop(...points[0], { r: 6, size: 3.5, tone: 'build' }),
      done && G.stop(...p.at(week + price / saves, price), { r: 7, size: 4, tone: 'build', fade }),
      !p.tall && G.text(x + 6, y + 32, [`${said} of paid plate work`, said], { ...look, fade, room: p.w - x - 6 }),
    ], { k: 'payback' })
  }

  const tell = (p, x, y, [text, note], { at, tone = 'ink', ...o }) => G.group([
    G.text(x + (at ? 0 : -p.big * 0.04), y, text, { size: p.big, weight: 800, tone, at, halo: true }), G.text(x, y + p.note + (p.tall ? 10 : 9), note, { size: p.note, weight: 600, at, halo: true }),
  ], o)

  const toggle = (p, key, i, s) => {
    const x = p.tall ? p.w - 158 : 0, y = p.tall ? i * 46 : 2 + i * 43, on = s[key], set = on > 0.5, worth = `${num(orders[key].worth / 100, { sign: true })} a week`
    return !G.bare && G.group([
      G.box(x, y, 156, 42, { fill: 'transparent' }),
      G.box(x + 1.5, y + 9.5, 39, 22, { r: 11, fill: set ? 'ink' : 'ground', line: 'ink', size: 3 }),
      G.dot(x + lerp(12.5, 29.5, on), y + 20.5, 7, { fill: set ? 'ground' : 'ink' }),
      G.text(x + 49, y + 17, orders[key].short, { size: 15, weight: 700, halo: true }),
      G.text(x + 49, y + 35, worth, { size: 14, halo: true }),
    ], { tap: `flip:${key}`, label: `${[...new Set([orders[key].short, orders[key].does])].join(': ')}, ${worth}, projected`, on: set })
  }

  const planTells = (p, s, times, week, back) => {
    const fade = part(s.step, 2.75, 3), base = p.crest + p.big * 0.68, before = fade * Math.max(s.close, s.move)
    if (!fade) return null
    const later = 'to earn it back, at best', room = p.w - G.width(later, p.note, 600) - p.left - 20, met = there(times, week)
    const wide = [`projected, ${met} of ${futures} replays are there by then`, `projected, ${met} of ${futures} are there by then`, `projected, in ${met} of ${futures}`]
    return G.group([
      tell(p, p.left, base, [`Week ${week}`, p.tall ? `projected, in ${met}\nof ${futures} replays` : G.fit(wide, room, p.note, 600)], { tone: 'build' }),
      ['close', 'move'].map((key, i) => toggle(p, key, i, s)),
      p.tall ? [
        G.text(p.line + 12, p.T(25.6), `${back} weeks`, { size: 26, weight: 800 }),
        G.text(p.line + 12, p.T(25.6) + 20, 'to earn it back,\nat best', { size: 14, weight: 600 }),
      ] : tell(p, p.w, base, [`${back} weeks`, later], { at: 'end' }),
      p.tall ? G.text(p.w, p.T(read().middle[0] + 2), 'as things are', { size: 14, weight: 600, tone: 'soft', at: 'end', mid: true, fade: before })
        : G.text(p.T(9), p.line - 26, `as things are, week ${read().middle[0]}`, { size: 15, weight: 600, tone: 'soft', fade: before }),
    ], { fade, k: 'plan' })
  }

  const headline = (p, s, guess) => {
    const gone = part(s.step, 0, 0.1), base = p.crest + p.big * 0.68, r = read()
    const told = s.step > 1.5 ? [`${r.low} to ${r.high} weeks`, 'projected, in 8 of 10 replays']
      : [`${((price - guess.money) / guess.pace).toFixed(1)} weeks`, guess.week < 0 ? 'at that week’s pace' : 'projected, at this week’s pace']
    return [
      gone < 1 && tell(p, p.tall ? 0 : p.T(0) + 22, p.tall ? base : p.line + 80, [whole(price - today), 'still to save'], { fade: 1 - gone, k: 'missing' }),
      s.step > 0.08 && s.step < 2.3 && tell(p, p.right, base, told, { fade: part(s.step, 0.08, 0.2) * (1 - part(s.step, 2, 2.25)) * Math.max(part(Math.abs(s.step - 1.5), 0, 0.15), 0.001), k: 'answer' }),
    ]
  }

  const alone = [
    'As things are, the money is there',
    'Closing alone brings the money',
    'Moving ships alone brings the money',
    'Both orders bring the money',
  ]
  const hopes = ['the weeks stay like this one', 'it brings what it promises', 'they bring what they promise', 'they bring what they promise']
  const verdicts = [
    { state: 'unknown', word: 'As things are', open: ['job-outer', orders.close.does] },
    { state: 'holds', word: 'Half the plan', open: ['ship', orders.move.does] },
    { state: 'holds', word: 'Half the plan', open: ['job-outer', orders.close.does] },
    { state: 'funded', word: 'Do both' },
  ]
  const scenes = [
    () => ({
      say: `${cr(wallet.floor)} stays in the wallet for next week’s fuel, ore and repairs. The other ${num(today / 100)} is saved. A second Foundry costs ${word(price / today)} times that.`,
      sign: { state: 'unknown', word: 'When?', figure: whole(price - today), note: 'Still to save for the Foundry.' },
    }),
    () => ({
      say: `At this week’s pace it takes ${straight.toFixed(1)} weeks. A week ago the same sum said ${((price - mondays.at(-2).money) / mondays.at(-2).pace).toFixed(1)}. The gray lines are the earlier answers.`,
      sign: { state: 'unknown', word: 'Certain?', figure: `${straight.toFixed(1)} weeks`, note: `At ${whole(pace)} a week.` },
    }),
    () => ({
      say: `We replayed this week’s ${num(sum(L.jobs, job => job.trips))} trips ${futures} times with other luck. Each line is one replay, and its dot lands in the week the money is there.`,
      sign: { state: 'unknown', word: 'Luck', figure: `${read().low} to ${read().high} weeks`, note: `One lost ship costs ${word(Math.round(ship / pace * 7))} days.` },
    }),
    s => {
      const now = answer(s), n = caseOf(s)
      return {
        say: `${alone[n]} by week ${now.week}, if ${hopes[n]}. The Foundry then saves ${whole(now.saves)} a week and takes ${now.back} weeks to earn back, at best.`,
        sign: { figure: `Week ${now.week}`, note: n === 3 ? `Projected, then ${now.back} to earn it back.` : 'Projected. Still to do:', ...verdicts[n] },
      }
    },
  ]
  const scene = s => scenes[Math.round(s.step)](s)

  const table = () => {
    const r = read(), wait = (money, each) => ((price - money) / each).toFixed(1), row = (...cells) => range(6).map(i => cells[i] ?? '')
    const both = r.times.map((times, n) => String(there(times, r.middle[n])))
    return { head: ['', 'Amount', 'As things are', 'Closing alone', 'Moving alone', 'Both'], rows: [
      row('Kept for next week’s bills', cr(wallet.floor)),
      row('Saved so far', cr(today)),
      row(goal.name, cr(price)),
      row('Still to save', cr(price - today)),
      row('Net income a week, projected', '', ...cases.map(([a, b]) => cr(pace + a * orders.close.worth + b * orders.move.worth))),
      row('Weeks in a straight line', '', ...cases.map(([a, b]) => wait(today, pace + a * orders.close.worth + b * orders.move.worth))),
      row(`Week in which half of ${futures} replays are there`, '', ...r.middle.map(String)),
      row('Replays there by that week', '', ...both),
      row('Work Exchange pays the Foundry for, a week', '', ...cases.map(([, b]) => cr(pays(b)))),
      row(`Weeks to earn ${whole(price)} back from that, at best`, '', ...cases.map(([, b]) => (price / pays(b)).toFixed(1))),
      row('Net income with the plan, projected', cr(pushed)),
      row('One lost ship', cr(ship)),
      row('Days of saving it costs, as things are', (ship / pace * 7).toFixed(1)),
      row(`Ships lost a week, if there by week ${r.low}`, String(r.few)),
      row(`Ships lost a week, if there in week ${r.high} or later`, String(r.many)),
      ...mondays.map(({ week, money, pace }) => row(`Net income ${week ? `${count(-week, 'week')} ago` : 'this week'}, and weeks to go at that pace`, cr(pace), wait(money, pace))),
      ...range(weeks, 1).map(week => row(week < weeks ? `Replays there in week ${week}` : `Replays there in week ${week} or later`, '', ...r.times.map(times => String(times.filter(t => inWeek(t) === week).length)))),
    ] }
  }

  G.figure('goal', {
    claim: 'The plan buys a Foundry in 3 weeks. It pays back in 28',
    rule: ['505', '506'],
    chip: () => ({ state: 'funded', figure: count(read().middle[3], 'week'), word: `with the plan, ${read().middle[0]} without it` }),
    state: { step: 0, close: 1, move: 1 },
    rest: { step: 3 },
    enter: () => G.walk(2, 3, 2300),
    pick: { step: (now, step) => ({ set: { step }, ms: Math.sqrt(Math.abs(step - now.step)) * (step < now.step ? 1300 : 2600), ease: flat }) },
    tap: { flip: (now, key) => ({ set: { [key]: now[key] ? 0 : 1 }, ms: 1200 }) },
    draw(s, v) {
      const p = layout(v), push = ease(part(s.step, 2, 2.72)), shut = s.close * push, moved = s.move * push
      const spot = ease(part(s.step, 0, 0.82)) * (past - 1), a = Math.min(past - 2, Math.floor(spot)), guess = G.mix(mondays[a], mondays[a + 1], spot - a)
      const { times, body } = s.step > 1 ? sheaf(p, ease(part(s.step, 1, 2)), shut, moved) : {}
      const begin = sum(mixed(shut, moved).map((share, n) => share * read().middle[n])), saves = pays(s.move)
      return { h: p.h, body: [ground(p, s), guesses(p, s, guess), payback(p, s, begin, saves), body, saved(p, s), target(p), heap(p, s, guess, shut, moved), luckTells(p, s), s.step > 2.5 && planTells(p, s, times, by(times, 0.5), Math.ceil(price / saves)), headline(p, s, guess)] }
    },
    controls: [{ kind: 'steps', key: 'step', label: 'From the wallet to a date', names: ['Six weeks so far', 'Straight on', 'With other luck', 'With the plan'] }],
    say: s => scene(s).say,
    sign: s => scene(s).sign,
    table,
  })
}
