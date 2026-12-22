{
  const { G } = globalThis
  const { cr, num, count, word, clamp, range, sum, lantern: L } = G

  L.future = { seed: 878, futures: 400, pool: 1000, weeks: 21 }

  const { goal, wallet, room, close, pushed, result: pace } = L
  const { seed: first, futures, pool: size, weeks } = L.future
  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))
  const free = wallet.laps.reduce((sums, lap) => [...sums, sums.at(-1) + lap], [wallet.opening - wallet.floor])
  const past = wallet.laps.length, today = free[past], ship = jobs.guard.lost[0].value
  const mondays = wallet.laps.map((lap, i) => ({ week: i + 1 - past, money: free[i + 1], pace: lap }))
  const notch = 1000000, cheap = goal.price - 6 * notch, dear = goal.price + 6 * notch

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
    const crew = (id, trips, less, now, plan) => ({ ends: ends[id].map(end => end - less), lost: jobs[id].lost.length, trips, now, plan })
    return [
      ...Object.keys(ends).map(id => crew(id, jobs[id].trips, 0, 1, Number(!close.includes(id)))),
      ...room.map(({ job: id, ships, each }) => {
        const job = jobs[id], per = job.trips / job.ships
        return crew(id, ships * per, job.net / job.trips - each / per, 0, 1)
      }),
    ]
  }
  const fly = (all, pick) => {
    const week = { now: -L.unexplained, plan: -L.unexplained, lost: 0 }
    for (const crew of all) {
      let money = 0, gone = 0
      for (let n = 0; n < crew.trips; n++) {
        const trip = pick(crew.ends.length)
        money += crew.ends[trip]
        if (trip < crew.lost) gone++
      }
      week.now += crew.now * money
      week.plan += crew.plan * money
      week.lost += crew.now * gone
    }
    return week
  }
  G.futures = once(() => {
    const pick = dice(first), all = crews(), pool = range(size).map(() => fly(all, pick))
    const add = (path, key, from) => {
      let at = from
      return [from, ...path.map(week => at += Math.round(week[key]))]
    }
    return range(futures).map(() => {
      const path = range(weeks).map(() => pool[pick(size)])
      return { now: add(path, 'now', today), plan: add(path, 'plan', today), lost: add(path, 'lost', 0) }
    })
  })

  const cross = (money, price) => {
    const k = money.findIndex(x => x >= price)
    return k < 0 ? Infinity : k - 1 + (price - money[k - 1]) / (money[k] - money[k - 1])
  }
  const inWeek = t => Math.min(weeks, Math.ceil(t))
  const by = (times, share) => inWeek(times.toSorted((a, b) => a - b)[Math.round(share * futures) - 1])
  const most = times => [by(times, 0.1), by(times, 0.9)]
  const read = price => {
    const all = G.futures(), now = all.map(f => cross(f.now, price)), plan = all.map(f => cross(f.plan, price)), [low, high] = most(now)
    const lost = wanted => {
      const rates = all.map((f, i) => [inWeek(now[i]), f.lost]).filter(([week]) => wanted(week)).map(([week, lost]) => lost[week] / week)
      return Math.round(sum(rates) / rates.length)
    }
    return {
      now, plan, low, high, straight: (price - today) / pace, soonest: inWeek(Math.min(...now)), last: inWeek(Math.max(...plan)),
      few: lost(week => week <= low), many: lost(week => week >= high), order: range(futures).toSorted((a, b) => now[a] - now[b] || a - b),
    }
  }

  const whole = centi => cr(G.snap(centi, 100))
  const span = ([low, high]) => low === high ? count(high, 'week') : `${low} to ${high} weeks`
  const names = ids => G.list(ids.map(id => jobs[id].name)).replace(' and ', ' and\u00a0')
  const moves = [
    [`Close ${names(close)}`, -sum(close, id => jobs[id].net)],
    [`Send ${sum(room, spot => spot.ships)} ships to ${names(room.map(spot => spot.job))}`, sum(room, spot => spot.ships * spot.each)],
  ]

  const layout = (v, price) => {
    const tall = v.w < 640, long = tall ? 17.8 : v.w / (past + weeks), top = tall ? 104 : 0, tower = tall ? 130 : 157
    const across = Math.floor(Math.sqrt(futures * long * 0.96 / tower)), pitch = tower * across / futures
    const empty = tall ? 0 : 432, full = tall ? v.w - tower - 8 : 176, unit = (full - empty) / (goal.price + wallet.floor)
    const T = week => top + (week + past) * long, M = money => empty + (money + wallet.floor) * unit, line = M(price)
    return {
      tall, wide: v.wide, w: v.w, h: tall ? T(weeks) + 34 : 458, pitch, across, zero: M(0), T, line, crest: tall ? 11 : full - tower - 3,
      left: tall ? 0 : T(4) + 20, right: tall ? 0 : T(inWeek((goal.price - today) / pace)) + 16,
      money: spot => (spot - empty) / unit - wallet.floor,
      at: (week, money) => tall ? [M(money), T(week)] : [T(week), M(money)],
      shelf: (along, away) => tall ? [line + away, along] : [along, line - away],
    }
  }

  const drawn = points => points.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join('')
  const grains = (p, points, o) => G.shape(points.map(([x, y]) => `M${(x - 0.01).toFixed(1)} ${y.toFixed(1)}h.01`).join(''), { size: p.pitch * 0.84, ...o })

  const weekly = [[0, 'now'], [4.5, 'week 5'], [9.5, 'week 10'], [14.5, 'week 15'], [weeks - 0.5, 'later']]
  const beside = (p, y) => {
    const near = weekly.map(([week]) => p.T(week)).find(mark => Math.abs(mark - y) < 19)
    return near == null ? y : near + (y < near ? -19 : 19)
  }

  const ground = p => {
    const look = { size: 14 }
    return G.group([
      G.shape(drawn([p.at(-past, -wallet.floor), p.at(weeks, -wallet.floor), p.at(weeks, 0), p.at(-past, 0)]), { fill: 'zone' }),
      G.rule(...p.at(-past, 0), ...p.at(weeks, 0), { tone: 'ink', size: 2 }),
      p.tall ? [
        G.text(5, p.T(weeks) - 25, 'must\nstay', { ...look, tone: 'soft' }),
        weekly.map(([week, name]) => G.text(p.w, p.T(week), name, { ...look, at: 'end', mid: true })),
      ] : [
        G.text(10, p.zero + 27, `${cr(wallet.floor)} must stay`, { size: 16, weight: 600, tone: 'soft', mid: true }),
        G.text(0, p.h - 5, `${past} weeks ago`, look),
        weekly.map(([week, name]) => G.text(Math.min(p.T(week), p.w - G.width(name, 14) / 2), p.h - 5, name, { ...look, at: 'middle' })),
      ],
    ], { k: 'ground' })
  }

  const saved = (p, s) => {
    const [x, y] = p.at(0, today), said = `${cr(today)} free`
    return G.group([
      G.shape(drawn(free.map((money, k) => p.at(k - past, money))), { line: 'ink', size: 4, cap: 'butt' }),
      s.step < 0.1 && G.rule(x, y, ...p.at(0, s.price), { tone: 'ink', size: 2, dash: '2 6', fade: 1 - s.step * 10 }),
      G.stop(x, y, { r: 7, size: 4 }),
      p.tall ? G.text(x + 13, y - 10, [said, num(today / 100)], { size: 15, weight: 700, room: p.line - x - 18 }) : G.text(x - 12, y - 14, said, { size: 16, weight: 700, at: 'end' }),
    ], { k: 'saved' })
  }

  const target = (p, s) => {
    const { line, tall } = p, size = p.wide ? 18 : 16, left = tall && p.w - line < 130, at = left ? 'end' : 'start', end = p.at(tall ? weeks + 1 : weeks, s.price)
    const x = tall ? line + (left ? -10 : 10) : 0, y = tall ? p.T(-past) + 12 : line - 45, name = s.price === goal.price ? goal.name : 'Next big thing'
    return G.group([
      G.rule(...p.at(-past, s.price), ...end, { tone: 'ink', size: 2.5 }),
      G.text(x, y, name, { size, weight: 800, at }),
      G.text(x, y + size + 3, whole(s.price), { size, weight: 600, at }),
      s.step > 1.7 && G.group(G.knob(...tall ? end : [14, line], { r: 13, way: tall ? 'h' : 'v', grab: 'price', label: 'Price of the next big thing', said: whole(s.price), now: Math.round(s.price / 100), low: cheap / 100, high: dear / 100 }), { fade: part(s.step, 1.7, 2) }),
    ], { k: 'target' })
  }

  const onward = (p, { week, money, pace }, price) => {
    const end = Math.min(week + (price - money) / pace, weeks)
    return drawn([p.at(week, money), p.at(end, money + pace * (end - week))])
  }

  const guesses = (p, s, guess) => {
    const seen = 1 - part(s.step, 1, 1.25)
    if (!s.step || !seen) return null
    const old = mondays.slice(0, -1).filter(monday => monday.week < guess.week)
    const asked = old.map(({ week, money, pace }) => ({ ago: week === -1 ? 'a week ago' : `${-week} weeks ago`, t: week + (s.price - money) / pace })).filter(({ t }) => t < weeks - 2)
    return G.group([
      old.map(monday => G.shape(onward(p, monday, s.price), { line: 'soft', size: 1.5, fade: 0.6 })),
      G.shape(onward(p, guess, s.price - notch / 2), { line: 'trade', size: 5, cap: 'butt', fade: 0.45 * part(s.step, 0, 0.1) }),
      G.group(asked.map(({ ago, t }) => G.text(...p.shelf(p.tall ? beside(p, p.T(t)) : p.T(t), 9), p.tall || p.wide ? `said ${ago}` : ago, { size: 14, tone: 'soft', at: p.tall ? 'start' : 'middle', mid: p.tall })), { fade: part(s.step, 0.9, 1) }),
    ], { fade: seen, k: 'guesses' })
  }

  const sheaf = (p, price, luck, push) => {
    const lanes = range(20).map(() => [])
    const times = G.futures().map((f, i) => {
      const money = f.now.map((x, k) => lerp(lerp(today + pace * k, x, luck), f.plan[k], push)), t = cross(money, price)
      const points = money.slice(0, t === Infinity ? weeks + 1 : Math.ceil(t)).map((x, k) => p.at(k, x))
      lanes[i % lanes.length].push(drawn(t === Infinity ? points : [...points, p.at(t, price)]))
      return t
    })
    return { times, body: G.group(lanes.map((lines, i) => G.shape(lines.join(''), { line: 'trade', size: 1, fade: lerp(0.17, 0.11, push), k: `lane-${i}` })), { k: 'sheaf' }) }
  }

  const seats = (p, order, times) => {
    const used = Array(weeks + 1).fill(0), all = []
    for (const i of order) {
      const week = inWeek(times[i]), n = used[week]++
      all[i] = p.shelf(p.T(week - 0.5) + p.pitch * (n % p.across - (p.across - 1) / 2), 3 + p.pitch * (Math.floor(n / p.across) + 0.5))
    }
    return all
  }

  const heap = (p, s, r, guess) => {
    const hit = guess.week + (s.price - guess.money) / guess.pace
    if (!s.step || hit > weeks) return null
    const rise = ease(part(s.step, 0.82, 1)), fall = part(s.step, 1, 2), push = part(s.step, 2, 3), spot = p.shelf(p.T(hit), 4)
    const tower = seats(p, r.order, r.now.map(() => r.straight)), spread = seats(p, r.order, r.now)
    const [from, to, along, away] = s.step <= 1 ? [tower.map(() => spot), tower, rise, rise]
      : s.step <= 2 ? [tower, spread, ease(part(fall, 0.12, 1)), ease(part(fall, 0, 0.42))]
      : [spread, seats(p, r.order, r.plan), ease(part(push, 0, 0.72)), ease(part(push, 0.45, 1))]
    const [tx, ty] = p.tall ? [away, along] : [along, away]
    return G.group([
      push > 0 && grains(p, spread, { line: 'soft', fade: 0.32 * ease(push), k: 'before' }),
      grains(p, from.map(([x, y], i) => [lerp(x, to[i][0], tx), lerp(y, to[i][1], ty)]), { line: 'build', fade: 0.7, k: 'arrivals' }),
      s.step < 1 && G.dot(...spot, 6, { fill: 'build', fade: 1 - part(s.step, 0.82, 0.95) }),
    ], { k: 'heap' })
  }

  const luckTells = (p, s, r) => {
    const fade = part(s.step, 1.75, 2) * (1 - part(s.step, 2, 2.2))
    if (!fade) return null
    const from = p.T(r.low - 1), to = p.T(r.high), away = p.tall ? 26 : 30, look = { size: p.tall ? 14 : 15, weight: 600 }
    const tell = (n, x, week, at) => {
      const ships = `lose ${count(n, 'ship')}`
      return p.tall ? G.text(p.line + away + 14, p.T(week), `${ships}\na week`, { ...look, mid: true })
        : G.text(x, p.line - away - 14, [`${ships} a week`, `lose ${n} a week`], { ...look, at, room: (to - from) / 2 - 8 })
    }
    return G.group([
      G.shape(drawn([p.shelf(from, away), p.shelf(from, away + 6), p.shelf(to, away + 6), p.shelf(to, away)]), { line: 'ink', size: 2, cap: 'butt' }),
      tell(r.few, from, clamp(r.low - 0.5, 6, 8), 'start'), tell(r.many, to, clamp(r.high - 0.5, 16, 19), 'end'),
    ], { fade, k: 'luck' })
  }

  const planTells = (p, s, r) => {
    const fade = part(s.step, 2.75, 3)
    if (!fade) return null
    const size = p.tall ? 15 : 17, x = p.tall ? p.zero + 10 : p.left, beside = x + 24 + Math.max(...moves.map(([text]) => G.width(text, size, 700)))
    const under = p.tall || p.w - beside < 150, was = span([r.low, r.high])
    let y = p.tall ? p.T(6.5) : p.line + 70
    return G.group([
      moves.map(([text, worth]) => {
        const lines = p.tall ? G.wrap(text, p.line - x - 16, size, 700) : [text], top = y, next = y + lines.length * 20
        y = next + (under ? 44 : 6)
        return [G.text(x, top, lines.join('\n'), { size, weight: 700 }), G.text(under ? x : beside, under ? next : top, `${cr(G.snap(worth, 100), { sign: true })} a week`, { size: size - 1 })]
      }),
      p.tall ? G.text(p.w, p.T(12), `as things are\n${was}`, { size: 14, weight: 600, tone: 'soft', at: 'end', mid: true })
        : G.text(p.T(r.low - 1), p.line - 32, `as things are, ${was}`, { size: 16, weight: 600, tone: 'soft' }),
    ], { fade, k: 'plan' })
  }

  const headline = (p, s, r, guess, times) => {
    const big = p.tall ? 40 : Math.min(62, Math.floor((p.w - p.right) / G.width('10 to 10 weeks', 1, 800))), base = p.crest + big * 0.68, gone = part(s.step, 0, 0.1)
    const tell = (x, y, [text, note], o) => G.group([
      G.text(x - big * 0.04, y, text, { size: big, weight: 800, tone: s.step > 2.5 ? 'build' : 'ink' }), G.text(x, y + (p.tall ? 25 : 27), note, { size: p.wide ? 18 : 16, weight: 600 }),
    ], o)
    const straight = [`${((s.price - guess.money) / guess.pace).toFixed(1)} weeks`, guess.week < 0 ? 'at that week’s pace' : 'projected, at this week’s pace']
    if (s.step <= 1) return [
      gone < 1 && tell(p.tall ? 0 : p.T(0) + 22, p.tall ? base : p.line + 80, [whole(s.price - today), 'still to save'], { fade: 1 - gone, k: 'missing' }),
      s.step > 0.08 && tell(p.right, base, straight, { fade: part(s.step, 0.08, 0.2), k: 'answer' }),
    ]
    const [low, high] = most(times), sure = `projected, in ${r.plan.filter(t => t <= high).length} of ${futures} futures`
    const said = low < high ? [span([low, high]), 'projected, in 8 of 10 futures'] : s.step > 2 ? [span([low, high]), sure] : straight
    return tell(lerp(p.right, p.left, ease(part(s.step, 2, 2.85))), base, said, { k: 'answer' })
  }

  const scenes = [
    s => ({
      say: `${cr(wallet.floor)} must stay in the wallet to keep the wheel turning. A second Foundry costs ${word(s.price / today)} times what is free.`,
      sign: { state: 'unknown', word: 'When?', figure: whole(s.price - today), note: 'Still to save for the Foundry.' },
    }),
    (s, r) => ({
      say: `At this week’s pace it takes ${r.straight.toFixed(1)} weeks. A week ago the same sum said ${((s.price - mondays.at(-2).money) / mondays.at(-2).pace).toFixed(1)}. The gray lines are the earlier answers.`,
      sign: { state: 'unknown', word: 'Certain?', figure: `${r.straight.toFixed(1)} weeks`, note: `At ${whole(pace)} a week.` },
    }),
    (s, r) => ({
      say: `Each line is a possible future, drawn from this week’s ${num(sum(L.jobs, job => job.trips))} trips. Its dot lands in the week the money is there.`,
      sign: { state: 'unknown', word: 'Luck', figure: span([r.low, r.high]), note: `One lost ship costs ${word(Math.round(ship / pace * 7))} days.` },
    }),
    (s, r) => ({
      say: r.last < r.soonest ? `With the plan, the unluckiest of ${futures} futures is there in week ${r.last}. As things are, the luckiest needs until week ${r.soonest}.`
        : `${whole(s.price)} would take ${span(most(r.plan))} with the plan and ${span([r.low, r.high])} as things are, projected.`,
      sign: { state: 'funded', word: 'Do both', figure: span(most(r.plan)), note: `${cr(G.snap(pushed - pace, 100), { sign: true })} a week, projected.` },
    }),
  ]
  const scene = s => scenes[Math.round(s.step)](s, read(s.price))

  const table = ({ price }) => {
    const r = read(price), there = (times, week) => String(times.filter(t => inWeek(t) === week).length), wait = (money, each) => ((price - money) / each).toFixed(1)
    const row = (...cells) => range(6).map(i => cells[i] ?? '')
    return { head: ['', 'Amount', 'Free money', 'Weeks to go', 'Futures, as things are', 'Futures, with the plan'], rows: [
      row('Must stay in the wallet', cr(wallet.floor)),
      row(price === goal.price ? goal.name : 'Next big thing', cr(price)),
      row('Still to save', cr(price - today)),
      row(`Start, ${past} weeks ago`, '', cr(free[0])),
      ...mondays.map(({ week, money, pace }) => row(week ? `Result ${count(-week, 'week')} ago` : 'Result this week', cr(pace), cr(money), wait(money, pace))),
      ...moves.map(([text, worth]) => row(`${text}, gain a week, projected`, cr(worth))),
      row('Result a week with the plan, projected', cr(pushed), '', wait(today, pushed)),
      row('One lost ship', cr(ship), '', (ship / pace).toFixed(1)),
      row(`Ships lost a week, if there by week ${r.low}`, '', '', '', r.few),
      row(`Ships lost a week, if there in week ${r.high} or later`, '', '', '', r.many),
      ...range(weeks, 1).map(week => row(week < weeks ? `There in week ${week}, projected` : 'There later, projected', '', '', '', there(r.now, week), there(r.plan, week))),
    ] }
  }

  G.figure('goal', {
    claim: `The Foundry is ${word(Math.round((goal.price - today) / pace))} weeks away by luck, or ${word(Math.ceil((goal.price - today) / pushed))} by plan`,
    rule: ['501', '505', '1003'],
    chip: () => {
      const { now, plan } = read(goal.price)
      return { state: 'funded', figure: `${by(plan, 0.5)} or ${by(now, 0.5)}`, word: 'weeks to the second Foundry' }
    },
    state: { step: 0, price: goal.price },
    enter: () => [{ set: { step: 0 }, ms: 1500 }, { set: { step: 1 }, ms: 2600, ease: flat }, { set: { step: 1 }, ms: 1300 }, { set: { step: 2 }, ms: 2600, ease: flat }],
    pick: { step: (now, step) => ({ set: { step, price: step < 2 ? goal.price : now.price }, ms: Math.sqrt(Math.abs(step - now.step)) * (step < now.step ? 1300 : 2600), ease: flat }) },
    press: { back: () => ({ price: goal.price }) },
    grab: { price: (now, { x, y }, _, v) => {
      const p = layout(v, now.price)
      return { price: clamp(G.snap(p.money(p.tall ? x : y), notch), cheap, dear) }
    } },
    nudge: { price: (now, { by }) => ({ price: clamp(now.price + by * notch, cheap, dear) }) },
    draw(s, v) {
      const p = layout(v, s.price), r = read(s.price)
      const spot = ease(part(s.step, 0, 0.82)) * (past - 1), a = Math.min(past - 2, Math.floor(spot)), guess = G.mix(mondays[a], mondays[a + 1], spot - a)
      const { times, body } = s.step > 1 ? sheaf(p, s.price, ease(part(s.step, 1, 2)), ease(part(s.step, 2, 3))) : {}
      return { h: p.h, body: [ground(p), guesses(p, s, guess), body, saved(p, s), target(p, s), heap(p, s, r, guess), luckTells(p, s, r), planTells(p, s, r), headline(p, s, r, guess, times)] }
    },
    controls: s => [
      { kind: 'steps', key: 'step', label: 'From the wallet to a date', names: ['Six weeks so far', 'Straight on', 'Your own trips', 'With the plan'] },
      s.price !== goal.price && { kind: 'press', name: 'back', label: `Back to ${cr(goal.price)}` },
    ],
    say: s => scene(s).say,
    sign: s => scene(s).sign,
    table,
  })
}
