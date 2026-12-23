{
  const { G } = globalThis
  const { h, cr, num, clamp, range, sum, lantern: L } = G

  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))
  const { outer } = jobs
  const others = sum(L.jobs.filter(job => job.id === 'idle' || job.id !== 'outer' && L.close.includes(job.id)), job => job.ships)
  const places = L.room.flatMap(room => range(room.ships).map(() => room.each))
  const found = real => clamp(real - others, 0, outer.ships)
  const elsewhere = real => sum(places.slice(others, others + found(real)))
  const near = step => step.leg == null ? step.stop < outer.short.stops : step.leg < outer.short.stops - 1
  const turned = sum(G.steps(outer).filter(near), step => step.total) + outer.short.home
  L.job = {
    now: outer.net, turned, closed: elsewhere(places.length),
    others, places: places.length, found: found(places.length), needed: range(places.length + 1).find(real => elsewhere(real) > turned),
  }

  const tones = { sales: 'trade', goods: 'goods', fuel: 'ink', fees: 'soft', repairs: 'soft', given: 'goods-edge', ships: 'short' }
  const common = { sales: 'Sales', fees: 'Fees', repairs: 'Repairs' }
  const ease = t => t * t * (3 - 2 * t)
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const flat = t => t
  const memo = make => {
    const kept = new Map()
    return (...keys) => {
      const key = keys.join('|')
      if (!kept.has(key)) kept.set(key, make(...keys))
      return kept.get(key)
    }
  }

  const handed = L.supply.units * L.supply.price
  const gives = job => job.id === L.supply.from ? 1 : job.id === L.supply.to ? -1 : 0

  const place = job => {
    let end = 0
    const used = job.route.map(() => 0)
    const stops = job.route.map(([name, ...lines], i) => {
      const from = end, wide = lines.length ? 0.42 + lines.length * 0.34 : 0.4
      end += wide + (i < job.route.length - 1 ? 1 : 0)
      return { name, from, to: from + wide, count: lines.length }
    })
    const spots = G.steps(job).map(step => {
      if (step.leg != null) return { ...step, from: stops[step.leg].to / end, to: stops[step.leg + 1].from / end }
      const stop = stops[step.stop], wide = (stop.to - stop.from) / stop.count
      return { ...step, at: (stop.from + wide * (used[step.stop]++ + 0.5)) / end, wide: wide / end }
    })
    return { stops: stops.map(stop => ({ ...stop, from: stop.from / end, to: stop.to / end })), spots }
  }

  const trace = (spots, parts, { lost, sway = 0 } = {}) => {
    const points = [[0, 0]]
    let v = 0
    for (const [j, spot] of spots.entries()) {
      if (spot.at != null) {
        const u = spot.at + sway * spot.wide
        points.push([u, v], [u, v += parts[j]])
        continue
      }
      points.push([spot.from, v])
      if (lost?.leg === spot.leg) return [...points, [lerp(spot.from, spot.to, lost.at), v]]
      points.push([spot.to, v += parts[j]])
    }
    return [...points, [1, v]]
  }

  const until = (points, u) => {
    const next = points.findIndex(p => p[0] > u)
    if (next < 0) return points
    const [a, b] = [points[next - 1], points[next]]
    return [...points.slice(0, next), [u, lerp(a[1], b[1], (u - a[0]) / (b[0] - a[0]))]]
  }

  const priced = (d, parts, share) => d.water < 0 ? parts : parts.map((x, j) => j === d.water ? d.given / d.job.trips * share : x)

  const studied = memo(id => {
    const job = jobs[id], { stops, spots } = place(job)
    const trips = G.trips(job).map(trip => ({ ...trip, sway: (trip.i * 0.7549 % 1 - 0.5) * 0.7 }))
    const water = spots.findIndex(spot => spot.kind === 'given'), given = gives(job) * handed
    const totals = spots.map(spot => spot.total), mean = totals.map(total => total / job.trips)
    const d = { job, stops, spots, trips, water, given, mean, loss: job.wrecks / job.trips, cut: null, leave: [], most: Math.max(...stops.map(stop => stop.count)) }
    if (job.short) {
      const last = spots.findIndex(spot => spot.leg === job.short.stops - 1)
      const kept = spots.slice(0, last)
      d.leave = stops.map((_, i) => {
        const leg = spots.findIndex(spot => spot.leg === i)
        return i > 0 && leg > 0 && `${trips.filter(trip => !(trip.lost?.leg < i) && sum(trip.parts.slice(0, leg)) > 0).length} leave ahead`
      })
      d.cut = { last, spots: [...kept, { ...spots[last], total: job.short.home }], v: sum(mean.slice(0, last)), home: job.short.home / job.trips, u: spots[last].from, to: spots[last].to }
    }
    const heights = [0, 1].flatMap(share => [mean, ...trips.filter(trip => !trip.lost).map(trip => trip.parts)].flatMap(parts => trace(spots, priced(d, parts, share)).map(p => p[1])))
    heights.push(sum(mean) - d.loss)
    const low = Math.min(...heights), high = Math.max(...heights), pad = (high - low) * 0.04
    return { ...d, low: low - pad, high: high + pad }
  })

  const plan = (d, v) => {
    if (v.w < 640) {
      const side = 126, head = 62, long = 336, from = side, to = v.w - 8
      return {
        tall: true, w: v.w, S: x => from + (x - d.low) / (d.high - d.low) * (to - from), U: u => head + u * long,
        get at() { return (u, x) => [this.S(x), this.U(u)] },
        dot: 6.2, ends: head + long + 12, room: 84, from, to, h: 498,
      }
    }
    const side = v.wide ? 270 : 176, long = v.w - side, high = v.wide ? 246 : 256, from = 10, to = from + high
    return {
      tall: false, w: v.w, S: x => from + (d.high - x) / (d.high - d.low) * high, U: u => u * long,
      get at() { return (u, x) => [this.U(u), this.S(x)] },
      dot: v.wide ? 7.6 : 6.2, ends: long + 14, room: side - 26, from, to, h: to + 112 + Math.max(0, d.most - 3) * 18,
    }
  }

  const drawn = points => points.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join('')

  const seats = (d, p, share) => {
    const ends = d.trips.filter(trip => !trip.lost).map(trip => ({ i: trip.i, end: sum(priced(d, trip.parts, share)) }))
    const row = end => Math.sign(p.S(end) - p.S(0)) * Math.ceil(Math.abs(p.S(end) - p.S(0)) / p.dot)
    const rows = Map.groupBy(ends.toSorted((a, b) => a.end - b.end), ({ end }) => row(end))
    const crowded = Math.max(...[...rows.values()].map(row => row.length)), gap = Math.min(p.dot, p.room / crowded)
    return new Map([...rows].flatMap(([row, list]) => list.map(({ i, end }, n) => {
      const across = p.S(0) + (row - Math.sign(row) / 2) * p.dot, along = p.ends + n * gap
      return [i, { end, x: p.tall ? across : along, y: p.tall ? along : across }]
    })))
  }

  const lag = trip => trip.i * 0.618 % 1 * 0.34
  const crowd = (d, p, s) => {
    const seat = seats(d, p, s.water), lanes = {}, dots = [], falls = [], spots = []
    for (const trip of d.trips) {
      const run = s.run * 1.62 - lag(trip), sit = seat.get(trip.i)
      if (run <= 0) continue
      const points = trace(d.spots, priced(d, trip.parts, s.water), trip), end = points.at(-1)[0]
      const here = until(points, clamp(run, 0, 1)).map(([u, x]) => p.at(u, x)), [x, y] = here.at(-1)
      const tone = sit?.end > 0 ? 'trade' : 'short'
      ;(lanes[`${tone}-${trip.i % 8}`] ??= []).push(drawn(here))
      if (sit) {
        const fly = ease(part(run, 1, 1.28))
        dots.push(h`<circle cx="${lerp(x, sit.x, fly)}" cy="${lerp(y, sit.y, fly)}" r="${p.dot * 0.42}" fill="${G.ink(tone)}"${s.step === 0 && s.run === 1 && h` data-tip="Trip ${trip.i + 1}: ${cr(G.snap(sit.end, 100), { sign: true })}"`}/>`)
      } else if (run >= end) {
        const fall = ease(part(run - end, 0, 0.3))
        falls.push(G.rule(x, y, p.tall ? lerp(x, p.from, fall) : x, p.tall ? y : lerp(y, p.to, fall), { tone: 'short', size: 3 }), G.icon('burst', x, y, (s.look === trip.i ? 38 : 26) * Math.min(1, fall * 3 + 0.3), { tone: 'short' }))
        if (s.step === 0 && s.run === 1) spots.push(G.box(x - 22, y - 22, 44, 44, { fill: 'transparent', tap: `lost:${trip.i}`, on: s.look === trip.i, label: `Lost ship, trip ${trip.i + 1}` }))
      }
    }
    return [
      Object.entries(lanes).toSorted(([a], [b]) => a < b ? -1 : 1).map(([k, lines]) => G.shape(lines.join(''), { line: k.split('-')[0], size: 1.3, fade: 0.36, k })),
      h`<g data-k="dots" opacity="${1 - part(s.step, 0, 0.5)}">${dots}</g>`, falls, spots,
    ]
  }

  const marks = d => {
    const step = [50, 100, 200, 500, 1000, 2000].find(x => (d.high - d.low) / 100 / x < 5.5) * 100
    return range(13).map(i => (i - 6) * step).filter(x => x && x > d.low && x < d.high)
  }

  const ground = (d, p, s) => {
    const zero = p.S(0), end = p.U(1)
    return G.group(p.tall ? [
      G.box(p.from, p.U(0), zero - p.from, end - p.U(0)),
      marks(d).map(x => G.rule(p.S(x), p.U(0), p.S(x), end)),
      G.rule(zero, p.U(0), zero, end, { tone: 'ink', size: 2 }),
    ] : [
      G.box(0, zero, end, p.to - zero),
      marks(d).map(x => G.rule(0, p.S(x), end, p.S(x))),
      G.rule(0, zero, end, zero, { tone: 'ink', size: 2 }),
    ], { fade: 1 - part(s.step, 1, 1.3), k: 'ground' })
  }

  const heights = (d, p, s) => !p.tall && s.step < 1.3 && G.group(
    marks(d).map(x => G.text(0, p.S(x) - 5, num(x / 100, { sign: true }), { size: 14, tone: 'soft', halo: true })),
    { fade: 1 - part(s.step, 1, 1.3), k: 'heights' })

  const railway = (d, p, s) => {
    const fade = 1 - part(s.step, 1, 1.3), bright = part(s.step, 0.5, 1), y = p.to + 22
    const gone = u => d.cut && u > d.cut.u + 0.01 ? 1 - 0.75 * s.cut : 1
    const turns = spot => d.cut && s.cut > 0.5 && spot.leg === d.job.short.stops - 1
    const cost = spot => spot.kind === 'given' ? d.given * s.water : turns(spot) ? d.job.short.home : spot.total
    const exact = d.spots.map(spot => cost(spot) / d.job.trips / 100), loss = d.loss / 100
    const parts = s.cut > 0.5 ? exact.map(Math.round) : G.settle(exact, Math.round(sum(exact) - loss) + Math.round(loss))
    const amount = spot => num(parts[d.spots.indexOf(spot)], { sign: true }), told = spot => `${spot.name} ${amount(spot)}`
    const spans = d.stops.map((stop, i) => {
      const said = d.spots.filter(spot => spot.stop === i).map(told), mid = (p.U(stop.from) + p.U(stop.to)) / 2
      const half = Math.max(G.width(stop.name, 17, 700), ...said.map(text => G.width(text, 15, 600))) / 2, x = clamp(mid, half, p.U(1) - half)
      const name = G.width(stop.name, 17, 700) / 2
      return { said, mid, x, left: x - name, right: x + name }
    })
    const stops = d.stops.map((stop, i) => {
      const { said, mid, x } = spans[i], long = Math.max(0, p.U(stop.to) - p.U(stop.from) - 30), top = mid - said.length * 9.5
      return G.group(p.tall ? [
        G.stop(12, mid, { tall: long, r: 8, size: 4 }),
        G.text(32, top + 5, stop.name, { size: 16, weight: 700 }),
        G.group(said.map((text, n) => G.text(32, top + 24 + n * 18, text, { size: 14, weight: 600 })), { fade: bright }),
        d.leave[i] && G.text(32, top + 24, d.leave[i], { size: 14, weight: 600, fade: 1 - part(s.step, 0, 0.4) }),
      ] : [
        G.stop(mid, y, { wide: long, r: 9, size: 4.5 }),
        G.text(x, y + 32, stop.name, { size: 17, weight: 700, at: 'middle' }),
        G.group(said.map((text, n) => G.text(x, y + 51 + n * 18, text, { size: 15, weight: 600, at: 'middle' })), { fade: bright }),
        d.leave[i] && G.text(x, y + 51, d.leave[i], { size: 15, weight: 600, at: 'middle', fade: 1 - part(s.step, 0, 0.4) }),
      ], { fade: gone(stop.from) })
    })
    const legs = d.spots.filter(spot => spot.leg != null && spot.total).map(spot => {
      const mid = (p.U(spot.from) + p.U(spot.to)) / 2, left = spans[spot.leg].right, right = spans[spot.leg + 1].left
      const text = [told(spot), amount(spot)], half = G.width(text[0], 15, 600) / 2 + 9
      return p.tall ? G.text(32, mid + 5, text[0], { size: 14, weight: 600, fade: gone(spot.from) })
        : G.text(right - left < half * 2 ? (left + right) / 2 : clamp(mid, left + half, right - half), y + 32, text, { size: 15, weight: 600, at: 'middle', room: right - left - 14, fade: gone(spot.from) })
    })
    const rail = (from, to, o) => G.track(p.tall ? [[12, p.U(from) + 12], [12, p.U(to) - 12]] : [[p.U(from) + 12, y], [p.U(to) - 12, y]], { size: 9, cap: 'butt', ...o })
    return G.group([
      d.cut ? [rail(0, 1, { fade: gone(1) }), s.cut > 0 && rail(0, d.cut.u)] : rail(0, 1),
      stops, G.group(legs, { fade: bright }),
    ], { fade, k: 'railway' })
  }

  const beam = ([ax, ay], [bx, by], size) => {
    const long = Math.hypot(bx - ax, by - ay) || 1, nx = -(by - ay) / long * size / 2, ny = (bx - ax) / long * size / 2
    return [[ax - nx, ay - ny], [bx - nx, by - ny], [bx + nx, by + ny], [ax + nx, ay + ny]]
  }
  const thick = (p, [ax, ay], [bx, by]) => {
    const long = p.tall ? bx - ax : by - ay, more = Math.max(0, 3 - Math.abs(long)) / 2 * (Math.sign(long) || 1)
    return p.tall ? [[ax - more, ay], [bx + more, by]] : [[ax, ay - more], [bx, by + more]]
  }
  const slab = (x, y, w, high) => [[x, y], [x + w, y], [x + w, y + high], [x, y + high]]
  const solid = (corners, o) => G.shape(`${drawn(corners)}Z`, o)

  const wrecked = count => `${G.capital(G.word(count))} lost ${count === 1 ? 'ship' : 'ships'}`
  const books = (d, s) => {
    const rows = {}, spots = s.cut >= 0.5 ? d.cut.spots : d.spots
    spots.forEach((spot, j) => {
      const total = spot.kind === 'given' ? d.given : spot.total
      if (!total) return
      const row = rows[spot.kind] ??= { kind: spot.kind, total: 0, names: new Set(), pieces: [] }
      row.total += total
      row.names.add(spot.name)
      row.pieces.push({ j, total })
    })
    if (d.job.wrecks && s.cut < 0.5) rows.ships = { kind: 'ships', total: -d.job.wrecks, names: new Set([wrecked(Math.round(s.m.ships * d.job.lost.length))]), pieces: [{ j: 'ships', total: -d.job.wrecks }] }
    const now = kind => kind === 'given' ? s.water : s.m[kind]
    const list = Object.values(rows), result = sum(list, row => G.snap(row.total * now(row.kind), 100))
    return {
      result,
      rows: list.toSorted((a, b) => (b.kind === 'sales') - (a.kind === 'sales') || Math.abs(b.total) - Math.abs(a.total))
        .map(row => ({ ...row, now: now(row.kind), name: row.names.size === 1 ? [...row.names][0] : common[row.kind], even: now(row.kind) - result / row.total })),
    }
  }

  const most = 2.4
  const table = (d, p, s) => {
    const { rows, result } = books(d, s)
    const top = p.tall ? 26 : 36, room = p.h - top - 4, head = p.tall ? 30 : 0, least = p.tall ? 74 : 52
    const biggest = Math.max(...rows.map(row => Math.abs(row.total)))
    const pitch = (row, scale) => Math.max(least, Math.abs(row.total) / biggest * scale + 14 + head)
    let low = 0, high = 280
    for (const _ of range(24)) {
      const mid = (low + high) / 2
      if (sum(rows, row => pitch(row, mid)) > room) high = mid
      else low = mid
    }
    const x0 = p.tall ? 1 : 190, unit = (p.w - x0 - (p.tall ? 14 : 170)) / most
    let y = top
    return { x0, unit, top, end: y + sum(rows, row => pitch(row, low)), result, rows: rows.map(row => {
      const tall = pitch(row, low), from = y
      y += tall
      return { ...row, thick: Math.max(8, Math.abs(row.total) / biggest * low), from, mid: from + head + (tall - head) / 2 }
    }) }
  }

  const looks = {
    given: { fill: 'ground', line: 'goods-edge', size: 2.5, dash: '6 4' },
    goods: { fill: 'goods', line: 'goods-edge', size: 1.2 },
  }
  const look = kind => looks[kind] ?? { fill: tones[kind] }

  const average = (d, p, s, t0) => {
    const grown = part(s.step, 0.15, 1), t = ease(part(s.step, 1, 1.9)), thin = 1 - part(s.step, 1, 1.2)
    const fold = ease(part(s.step, 2, 2.55)), kept = 1 - part(s.step, 2.6, 2.75)
    if (grown <= 0 || kept <= 0) return null
    const parts = priced(d, d.mean, s.water), after = j => d.cut && j >= d.cut.last
    const goals = new Map(t0.rows.flatMap(row => {
      let y = row.mid - row.thick / 2
      return row.pieces.map(({ j, total }) => {
        const high = row.thick * total / row.total, from = y
        y += high
        return [j, slab(t0.x0, from, Math.max(0.5, t0.unit * row.now), high)]
      })
    }))
    const heap = fold > 0 ? folded(d, p) : null
    const toward = (corners, goal, t) => goal ? corners.map(([x, y], n) => [lerp(x, goal[n][0], t), lerp(y, goal[n][1], t)]) : corners
    const fly = (corners, j) => toward(toward(corners, goals.get(j), t), heap?.get(j), fold)
    let v = 0
    const pieces = d.spots.map((spot, j) => {
      const from = v
      v += parts[j]
      const upright = spot.at != null, [a, b] = upright ? [[spot.at, from], [spot.at, v]] : [[spot.from, from], [spot.to, v]]
      const reach = part(grown, a[0], Math.max(b[0], a[0] + 0.03))
      if (reach <= 0 || !spot.total && spot.kind !== 'given') return null
      const dropped = s.cut * after(j), gone = goals.has(j) ? 1 : 1 - t
      const line = [p.at(...a), p.at(lerp(a[0], b[0], reach), lerp(a[1], b[1], reach))]
      return solid(fly(beam(...upright ? thick(p, ...line) : line, upright ? 13 : 8), dropped > 0.5 ? null : j), { ...look(spot.kind), fade: kept * (1 - 0.8 * dropped) * (dropped ? 1 - t : gone), k: `piece-${j}` })
    })
    const spot = x => p.tall ? [p.S(x), p.ends + 4] : [p.ends + 4, p.S(x)]
    const points = trace(d.spots, parts), turn = d.cut && points.findIndex(q => q[0] >= d.cut.u)
    const mean = list => G.shape(drawn(until(list, grown).map(q => p.at(...q))), { line: 'ink', size: 3.5 })
    const home = d.cut && p.at(d.cut.to, d.cut.v + d.cut.home * s.cut)
    return [
      G.group(d.cut ? [
        G.group(mean(points), { fade: 1 - 0.8 * s.cut }),
        s.cut > 0 && mean(points.slice(0, turn + 1)),
      ] : mean(points), { fade: thin, k: 'mean' }),
      pieces,
      d.loss > 0 && G.group(solid(fly(beam(spot(v), spot(v - d.loss), 13), 'ships'), { fill: 'short' }), { fade: kept * part(s.step, 0.9, 1) * (1 - s.cut), k: 'ships' }),
      d.cut && s.cut > 0 && [
        solid(fly(beam(p.at(d.cut.u, d.cut.v), home, 8), d.cut.last), { fill: 'ink', k: 'home' }),
        G.group([
          G.shape(drawn([home, p.at(1, d.cut.v + d.cut.home)]), { line: 'ink', size: 3, dash: '1 8' }),
          G.stop(...home, { r: 8, size: 4 }),
          p.tall ? G.text(home[0] - 16, home[1], 'Aurora', { size: 14, weight: 700, at: 'end', mid: true, halo: 'zone' }) : G.text(home[0], home[1] - 18, 'Aurora', { size: 16, weight: 700, at: 'middle' }),
        ], { fade: s.cut * thin }),
      ],
    ]
  }

  const ending = (d, p, s) => {
    const fade = part(s.step, 0.85, 1) * (1 - part(s.step, 1, 1.25))
    if (fade <= 0) return null
    const net = lerp(sum(priced(d, d.mean, s.water)) - d.loss, d.cut ? d.cut.v + d.cut.home : 0, s.cut)
    const said = num(net / 100, { sign: true }), tone = net < 0 ? 'short' : 'ink'
    const lost = d.loss > 0 && s.cut < 0.5 && `${wrecked(d.job.lost.length)} ${num(-d.loss / 100)}`
    if (p.tall) return G.group([
      lost && G.text(0, p.ends + 9, lost, { size: 14, weight: 700, tone: 'short' }),
      G.text(0, 36, said, { size: 44, weight: 800, tone }),
      G.text(G.width(said, 44, 800) + 10, 36, lost ? 'a trip, lost ships counted' : 'a trip', { size: 16, weight: 600 }),
    ], { fade, k: 'ending' })
    const x = p.ends + 26, y = clamp(p.S(net) + 14, p.from + 40, p.to - 46)
    return G.group([
      G.text(x, y, said, { size: 48, weight: 800, tone }),
      G.text(x, y + 25, 'a trip', { size: 18, weight: 600 }),
      lost && G.text(x, y + 49, [lost, lost.replace(/^.* lost/, 'Lost')], { size: 15, weight: 700, tone: 'short', room: p.w - x }),
    ], { fade, k: 'ending' })
  }

  const counts = (d, p, s) => {
    const fade = part(s.run, 0.8, 1) * (1 - part(s.step, 0, 0.4))
    if (fade <= 0) return null
    const ends = d.trips.filter(trip => !trip.lost).map(trip => sum(priced(d, trip.parts, s.water)))
    const ahead = ends.filter(x => x > 0).length, lost = d.job.lost.length
    const pair = (x, y, at, count, words, tone, size = 44) => [G.text(x, y, num(count), { size, weight: 800, at, tone }), G.text(x, y + size / 2, words, { size: 15, weight: 600, at, halo: !p.tall })]
    const never = lost > 0 && `${G.word(lost)} never came home`
    return G.group(p.tall ? [
      pair(p.w, 29, 'end', ahead, 'home ahead', 'trade', 38),
      pair(0, 29, 'start', ends.length - ahead, lost ? `home behind, ${G.word(lost)} never home` : 'home behind', 'short', 38),
    ] : [
      pair(p.w, p.from + 36, 'end', ahead, 'came home ahead', 'trade'),
      pair(p.w, p.to + 14, 'end', ends.length - ahead, 'came home behind', 'short'),
      never && G.text(p.w, p.to + 57, never, { size: 15, weight: 600, at: 'end', tone: 'short' }),
    ], { fade, k: 'counts' })
  }

  const limit = ({ kind, even, total }, job) => {
    const safe = total < 0 ? Math.floor : Math.ceil
    if (even < 0) return kind === 'given' ? 'any price' : 'never'
    if (kind === 'given') return `${cr(safe(even * L.supply.price))} each`
    if (kind === 'ships') return `${G.word(safe(even * job.lost.length)).replace(/^no$/, 'none')} lost`
    if (even > 2) return `${even >= 10 ? num(safe(even)) : (safe(even * 10) / 10).toFixed(1)} times`
    const by = safe((even - 1) * 100)
    return by < 0 ? `${-by}% lower` : `${by}% higher`
  }

  const levers = (d, p, s, t0) => {
    const fade = part(s.step, 1.6, 2) * (1 - part(s.step, 2, 2.15))
    if (fade <= 0) return null
    const { x0, unit, rows, result, top, end } = t0, now = x0 + unit, edge = x0 + unit * most, pays = result >= 0
    return G.group([
      !p.tall && G.rule(x0, top, x0, end, { tone: 'ink', size: 2 }),
      G.text(now, p.tall ? 13 : 22, 'this week', { size: 14, weight: 700, at: 'middle' }),
      G.text(p.w, p.tall ? 13 : 22, pays ? 'pays until' : 'pays from', { size: 14, weight: 700, at: 'end' }),
      rows.map(row => {
        const { from, mid, thick, kind, total, even } = row, x = x0 + unit * row.now, half = Math.max(17, thick / 2 + 5)
        const said = limit(row, d.job), y = mid - thick / 2
        const goal = x0 + unit * clamp(even, 0, most), wide = goal - x, beyond = even > most
        const name = kind === 'given' && !pays ? 'Water, if priced' : row.name, value = cr(G.snap(total * row.now, 100))
        return [
          Math.abs(wide) > 2 && even > 0 && G.box(Math.min(x, goal), y, Math.abs(wide), thick, pays ? { fill: total > 0 ? 'ground' : tones[kind], fade: total > 0 ? 0.4 : 0.16 } : { fill: total > 0 ? 'none' : 'ground', line: total > 0 ? 'short' : null, dash: '6 5', fade: total > 0 ? 1 : 0.55 }),
          !beyond && even > 0 && G.rule(goal, mid - half, goal, mid + half, { tone: 'ink', size: 5, cap: 'round' }),
          beyond && G.arrow([[edge - 16, mid], [edge, mid]], { tone: 'ink', size: 3 }),
          p.tall ? [
            G.text(0, from + 24, `${name} ${value}`, { size: 15, weight: 700 }),
            G.text(p.w, from + 24, said, { size: 15, weight: 700, at: 'end', tone: said === 'never' ? 'short' : 'ink' }),
          ] : [
            G.text(0, mid - 2, name, { size: 17, weight: 700 }),
            G.text(0, mid + 17, value, { size: 15 }),
            G.text(p.w, mid + 6, said, { size: 17, weight: 700, at: 'end', tone: said === 'never' ? 'short' : 'ink' }),
          ],
          G.rule(now, mid - half, now, mid + half, { tone: 'ink', size: 1.5, dash: '2 4' }),
          G.knob(x, mid, { r: 14, grab: `m:${kind}`, label: kind === 'ships' ? 'Lost ships' : name, said: kind === 'given' ? value : `${Math.round(row.now * 100)} percent of this week, ${value}`, now: Math.round(row.now * 100), low: 0, high: most * 100 }),
        ]
      }),
    ], { fade, k: 'levers' })
  }

  const deck = p => {
    const { now, closed, places } = L.job, right = p.tall ? 2 : p.w >= 900 ? 270 : 206
    const zero = (p.w - right) / (1 - closed / now)
    return {
      zero, scale: -zero / now, high: p.tall ? 42 : 46, row: i => (p.tall ? 2 : 4) + i * (p.tall ? 82 : 60),
      slots: { y: p.tall ? 330 : 254, high: p.tall ? 48 : 44, each: (p.w - 34) / places },
    }
  }

  const folded = (d, p) => {
    const { zero, high, row } = deck(p), costs = [...d.spots.map((spot, j) => [j, spot.total]), ['ships', -d.job.wrecks]]
    const all = -sum(costs, ([, total]) => Math.min(0, total))
    let x = 0
    return new Map(costs.map(([j, total]) => {
      const from = x, wide = Math.max(0, -total) / all * zero
      x += wide
      return [j, total > 0 ? slab(zero, row(0), 0.5, high) : slab(from, row(0), wide, high)]
    }))
  }

  const linked = (x, y, at, words, o) => {
    const [before, id, after] = words, { name } = jobs[id], wide = text => G.width(text, o.size, o.weight)
    const start = (at === 'end' ? x - wide(before + name + after) : x) + wide(before), end = start + wide(name)
    return [
      G.text(x, y, before + name + after, { ...o, at }),
      G.rule(start, y + 4, end, y + 4, { tone: 'trade', size: 2 }),
      G.box(start - 4, y - 20, end - start + 8, 30, { fill: 'transparent', tap: `open:${id}`, label: `Open ${name}` }),
    ]
  }

  const planned = (x, y, wide, high, o = {}) => G.group([
    G.box(x, y, wide, high, { fill: 'trade', fade: 0.42, r: o.r }),
    G.box(x + 1, y + 1, wide - 2, high - 2, { fill: 'none', line: 'trade', size: 2, r: o.r }),
  ], o)

  const options = (d, p, s, v) => {
    if (!d.cut || s.step < 2 || s.step === 2 && !s.still) return null
    const q = deck(p), { zero, scale, high, row } = q, { now, turned, needed } = L.job, real = Math.round(s.real)
    const wins = v.now.real >= needed ? 2 : 1, here = part(s.step, 2.6, 2.85), last = part(s.step, 2.7, 3)
    const closed = elsewhere(s.real) * ease(last), size = p.tall ? 17 : 20, name = 'Turn back at Borealis', reach = turned * scale, long = value => value > 0 ? Math.max(3, value * scale) : 0
    const place = (i, value) => p.tall ? [zero - 10, row(i) + high / 2, 'end'] : [zero + long(value) + 14, row(i) + high / 2 - 8, 'start']
    const amount = (i, value, o = {}) => {
      const [x, y, at] = place(i, value), big = p.tall ? (i === wins ? 34 : 22) : i === wins ? 42 : 26
      return [
        G.text(x, y, num(value / 100, { sign: true }), { size: big, weight: 800, at, mid: true, ...o }),
        !p.tall && G.text(x, y + big / 2 + 15, [['this week'], ['a week, projected'], ['its ships elsewhere, a week, projected', 'its ships elsewhere, projected', 'elsewhere, projected']][i], { size: 15, weight: 600, room: p.w - x }),
      ]
    }
    const title = (i, text, o = {}) => p.tall ? G.text(i ? 0 : 12, row(i) + high / 2, text, { size, weight: 800, mid: true, ...o }) : G.text(zero - 14, row(i) + 21, text, { size, weight: 800, at: 'end', ...o })
    const under = (i, words, o = {}) => {
      const [x, y, at] = p.tall ? [0, row(i) + high + 18, 'start'] : [zero - 14, row(i) + 40, 'end']
      return Array.isArray(words) ? linked(x, y, at, words, { size: 15, weight: 500 }) : G.text(x, y, words, { size: 15, at, ...o })
    }
    const inside = p.tall ? {} : { tone: 'ground' }
    const settled = s.still && p.tall ? 1 : 0, lift = s.still ? 54 : 0
    const along = (a, b) => Math.max(settled, ease(part(s.step, a, b))), move = along(2.08, 2.65), drop = along(2, 2.32), follow = along(2.15, 2.75), sink = along(2.3, 2.75), flipped = along(2, 2.2)
    const [x, wide, tall, round] = [[0, zero], [50, reach], [28, high], [14, 0]].map(([a, b]) => lerp(a, b, move)), y = lerp(lift - 54, row(1), drop)
    const [from, to, ty, at] = p.tall ? [61, 0, row(1) + high / 2 + size * 0.35, 'start'] : [61 + G.width(name, 17, 600), zero - 14, row(1) + 21, 'end']
    const lost = `${G.word(d.job.lost.length)} lost ships counted`, gone = d.job.ships - found(real)
    return [
      G.group([
        G.box(0, row(0), zero, high, { fill: 'short' }),
      ], { fade: part(s.step, 2.45, 2.62), k: 'as-now' }),
      G.group([title(0, 'Fly on as now', { tone: 'ground' }), under(0, lost, inside), amount(0, now, p.tall ? { tone: 'ground' } : { tone: 'short' })], { fade: here, k: 'as-now-said' }),
      G.group([
        G.box(x + 1.5, y + 1.5, wide - 3, tall - 3, { fill: 'ground', line: 'ink', size: 3, r: round }),
        G.box(x, y, wide, tall, { fill: 'ink', r: round, fade: flipped }),
        G.dot(x + lerp(14, wide - 14, flipped), y + tall / 2, 8, { fill: flipped > 0.5 ? 'ground' : 'ink' }),
      ], { fade: settled ? 0 : 1 - part(move, 0.3, 0.7), k: 'pill' }),
      planned(x, y, wide, tall, { r: round, fade: settled ? here : part(move, 0.3, 0.7), k: 'turned' }),
      G.text(lerp(from, to, follow), lerp(lift - 35, ty, sink), name, { size: lerp(17, size, follow), weight: lerp(600, 800, follow), at, halo: follow < 1, fade: settled ? here : 1, k: 'turned-name' }),
      G.group([under(1, `${p.tall ? 'projected, ' : ''}${d.job.trips} trips at ${num(turned / d.job.trips / 100)} each`), amount(1, turned)], { fade: here, k: 'turned-said' }),
      closed > 0 && planned(zero, row(2), long(closed), high, { k: 'closed' }),
      G.group([
        title(2, 'Close it'),
        under(2, [`${p.tall ? 'projected, ' : ''}${found(real)} find work on `, 'freight', `, ${gone} ${p.tall && p.w < 330 ? '' : 'find '}none`]),
        amount(2, closed),
      ], { fade: here, k: 'closed-said' }),
      G.rule(zero, row(0) - 4, zero, row(2) + high + 4, { tone: 'ink', size: 2, fade: here }),
      open(p, s, q, last),
    ]
  }

  const open = (p, s, { slots: { y, high, each } }, fade) => {
    if (fade <= 0) return null
    const { places, needed } = L.job, real = Math.round(s.real), shown = Math.min(real, places * fade), wide = each - 1.6
    const cells = (from, to) => range(Math.max(0, Math.ceil(to - from)), from).map(i => `M${(i * each).toFixed(2)} ${y}h${wide.toFixed(2)}v${high}h${(-wide).toFixed(2)}z`).join('')
    const mark = needed * each - 0.8, text = { size: p.tall ? 14 : 15, weight: 600 }, room = others * each - 10
    const all = real < places ? `${real} of ${places} places real` : `${places} open places`, taken = `${Math.min(others, real)} for other free ships`
    return G.group([
      G.shape(cells(0, places), { fill: 'zone', k: 'slots' }),
      G.shape(cells(0, Math.min(others, shown)), { fill: 'soft', fade: 0.55, k: 'slots-others' }),
      G.shape(cells(others, shown), { fill: 'trade', fade: 0.55, k: 'slots-outer' }),
      G.text(0, y - 10, [!p.tall && `${all}, ${taken}`, taken].filter(Boolean), { ...text, room }),
      found(real) > 0 && G.text(others * each, y - 10, [`${found(real)} for ships from Outer run`, `${found(real)} for Outer run`], { ...text, room }),
      G.rule(mark, y - 5, mark, y + high + 7, { tone: 'ink', size: 3, cap: 'round' }),
      p.tall && G.text(0, y + high + 23, all, { ...text, weight: 800, room: mark - 60 }),
      G.text(mark, y + high + 23, `${needed} are enough`, { ...text, weight: 800, at: 'middle' }),
      G.knob(real * each + 14, y + high / 2, { r: 14, grab: 'real', label: 'Open places that are real', said: `${real} of ${places}`, now: real, low: 0, high: places }),
    ], { fade, k: 'open' })
  }

  const ones = { sales: 1, goods: 1, fuel: 1, fees: 1, repairs: 1, ships: 1 }
  const moved = s => Boolean(s.water || s.cut || Object.values(s.m).some(x => x !== 1))
  const dragged = (now, kind, value, d) => {
    if (kind === 'given') return { water: clamp(G.snap(value, 0.05), 0, most) }
    const step = kind === 'ships' ? 1 / d.job.lost.length : 0.05
    return { m: { ...now.m, [kind]: clamp(G.snap(value, step), 0, Math.floor(most / step) * step) } }
  }

  const n = centi => num(Math.abs(centi) / 100)
  const facts = d => {
    const { job } = d, live = d.trips.filter(trip => !trip.lost), ends = live.map(trip => trip.end).toSorted((a, b) => a - b)
    const net = job.back - job.out - job.wrecks, half = ends.length / 2
    const late = d.spots.findIndex(spot => spot.name === 'Late')
    return {
      late: late < 0 ? 0 : live.filter(trip => trip.end <= 0 && trip.parts[late]).length, fines: late < 0 ? 0 : d.spots[late].total,
      early: d.cut ? d.trips.filter(trip => sum(trip.parts.slice(0, d.cut.last)) > 0).length : 0,
      net, per: net / job.trips, low: ends[0], usual: (ends[Math.ceil(half) - 1] + ends[Math.floor(half)]) / 2, top: ends.at(-1),
      ahead: ends.filter(x => x > 0).length, deep: Math.min(...trace(d.spots, d.mean).map(q => q[1])),
      priced: d.trips.filter(trip => !trip.lost && sum(priced(d, trip.parts, 1)) > 0).length,
      watered: net + d.given, total: kind => Math.abs(sum(d.spots.filter(spot => spot.kind === kind), spot => spot.total)),
    }
  }

  const signed = (centi, v) => v.narrow ? num(centi / 100, { sign: true }) : cr(G.snap(centi, 100), { sign: true })
  const to = id => h`<a href="#job-${id}">${jobs[id].name}</a>`
  const sends = (id, v) => {
    const { ships, each } = L.room.find(room => room.job === id)
    return { state: 'funded', word: `Send ${ships} more`, figure: signed(ships * each, v), note: `A week, projected. About ${n(each)} a ship.`, open: ['ship', `See the ${ships} places`] }
  }
  const spared = id => -jobs[id].net - jobs[id].wrecks
  const closes = (id, v, open) => ({ state: 'funded', word: 'Close it', figure: signed(-jobs[id].net, v), note: jobs[id].wrecks ? `In a week like this one. ${n(spared(id))} even if no ship is lost.` : 'A week, projected. The loss stops.', open })
  const both = G.list(L.close.map(id => jobs[id].name))

  const stories = {
    exchange: (f, d) => ({
      claim: `Exchange spends ${n(f.deep)} before it sells, and makes ${n(f.per)} a trip`,
      order: (s, v) => sends('exchange', v),
      say: [
        'Every line is one trip. It sinks while the ship buys ore, fuel and work, and jumps when the plate sells at Aurora.',
        `The average trip is ${n(f.deep)} down before it sells anything. One lost ship costs every trip another ${n(d.loss)}.`,
        'Each bar is this week’s money, each thick mark is where Exchange stops paying. The price of plate has the least room.',
      ],
    }),
    guests: (f, d) => ({
      claim: `Guests makes ${n(f.per)} a trip, or ${n(f.watered / d.job.trips)} if it pays for its water`,
      order: (s, v) => ({ state: 'holds', word: 'Keep it', figure: signed(s.water > 0.5 ? f.watered : f.net, v), note: `Pay at most ${cr(Math.floor(f.net / L.supply.units))} for a water.`, open: ['job-ice', 'Deep ice mines it'] }),
      say: [
        s => s.water ? `With the water paid for, ${f.priced} of ${d.job.trips} trips come home ahead. Without, ${f.ahead} do.`
          : `${f.ahead} of ${d.job.trips} trips came home ahead. Aurora’s rooms and bar bring in all of it.`,
        h`The water costs nothing here, because ${to('ice')} mined it. Priced, the average trip keeps ${n(f.watered / d.job.trips)} instead of ${n(f.per)}.`,
        `Guests would still pay with water at ${cr(Math.floor(f.net / L.supply.units))} each. That is the most it should ever pay for it.`,
      ],
    }),
    salvage: (f, d) => ({
      claim: `One wreck made ${n(f.top)} of Salvage’s ${n(f.net)} this week`,
      order: () => ({ state: 'holds', word: 'Keep, plan on little', note: `The usual trip ends ${n(f.usual)} behind. One wreck made the week.` }),
      say: [
        `A single wreck brought home ${n(f.top)}. ${d.job.trips - f.ahead} of the ${d.job.trips} trips came home behind.`,
        `The average trip makes ${n(f.per)}, the usual one ends ${n(f.usual)} behind. Do not plan next week on the average.`,
        'Scrap could fetch a third less and Salvage would still pay. But that mark rests on one lucky find.',
      ],
    }),
    freight: (f, d) => ({
      claim: `Freight makes ${n(f.per)} a trip, ahead on ${f.ahead} of ${d.job.trips}`,
      order: (s, v) => sends('freight', v),
      say: [
        `${f.ahead} of ${d.job.trips} trips came home ahead, none of them by much. ${G.capital(G.word(f.late))} of the ${d.job.trips - f.ahead} that did not were late.`,
        `Fuel eats ${Math.round(f.total('fuel') / f.total('sales') * 100)}% of every fare. Late deliveries cost ${cr(G.snap(-f.fines, 100))} in the week.`,
        'The fare is the mark to watch. Fuel could cost three quarters more before Freight stops paying.',
      ],
    }),
    ice: (f, d) => ({
      claim: `Deep ice makes ${n(f.watered / d.job.trips)} a trip once its water counts at ${G.amount(L.supply.price)}`,
      order: (s, v) => ({ state: 'holds', word: 'Keep it', figure: signed(f.watered, v), note: `This week, with its water at ${cr(L.supply.price)}.`, open: ['job-guests', 'Guests needs it'] }),
      say: [
        s => s.water ? h`Same trips, same week. The ${n(L.supply.units / d.job.trips * 100)} water each trip hands to ${to('guests')} now counts at ${cr(L.supply.price)} apiece.`
          : h`${d.job.trips - f.ahead} of ${d.job.trips} trips come home behind. Each one hands ${n(L.supply.units / d.job.trips * 100)} water to ${to('guests')}, and the books say zero.`,
        h`Price that water at what ${to('guests')} would pay a stranger, and the average trip ends ${n(f.watered / d.job.trips)} ahead instead of ${n(f.per)} behind.`,
        h`Deep ice pays from ${cr(Math.ceil(-f.net / L.supply.units))} a water. A stranger would charge ${to('guests')} ${cr(L.supply.price)}, so mining is the cheaper way.`,
      ],
    }),
    vega: (f, d) => ({
      claim: 'Vega burns nine thousand to bring home six',
      order: (s, v) => closes('vega', v, ['job-outer', `Close ${both}`]),
      say: [
        `Only ${G.word(f.ahead)} of ${d.job.trips} trips came home ahead. This is no run of bad luck.`,
        'Three hundred of fuel, two hundred of ore. There is nothing else on this trip to improve.',
        'Ore would have to sell for half as much again, or the fuel cost a third less.',
      ],
    }),
    outer: (f, d) => ({
      claim: `Outer run loses ${n(f.per)} on the average trip`,
      card: () => ({ does: `Close ${both}`, why: `${G.capital(G.word(f.ahead))} of ${d.job.trips} trips came home ahead. Brings ${n(sum(L.close, spared))} even if no ship is lost.`, gain: -sum(L.close, id => jobs[id].net), each: 'a week', counted: true, sure: true }),
      order: (s, v) => s.step < 3 || s.real >= L.job.needed ? closes('outer', v, ['job-vega', 'Close Vega too'])
        : { state: 'holds', word: 'Turn back', figure: signed(turned, v), note: `A week, projected. Closing needs ${L.job.needed} places.` },
      say: [
        `${f.early} of ${d.job.trips} trips are ahead when they leave Borealis. Only ${G.word(f.ahead)} are ahead at home, and ${G.word(d.job.lost.length)} ships never came back.`,
        s => s.cut ? `Turn back at Borealis and the average trip brings home ${n(d.cut.v + d.cut.home)}. The loss stops, but that is all.`
          : `The average trip leaves Borealis ${n(d.cut.v)} ahead. Far Reach costs ${n(d.cut.v - sum(d.mean))} more than it sells, before the two lost ships.`,
        s => s.cut ? 'Without Far Reach the job stands on its own. It earns little, so watch the price at Borealis.' : 'Free fuel would not save it. Losing no ships would not save it. Prices would have to more than double.',
        s => s.real < L.job.needed ? `With ${G.count(s.real, 'place')}, ${found(s.real) || 'none'} of its ${d.job.ships} ships would find work. Turning back at Borealis brings home more.`
          : h`The loss stops, and ${found(s.real)} of its ${d.job.ships} ships find work on ${to('freight')}. Their ${n(elsewhere(s.real))} is part of moving ${L.job.places} ships. Closing wins as long as at least ${L.job.needed} of the ${L.job.places} open places are real.`,
      ],
    }),
  }

  const pours = (d, step, v) => d.water >= 0 && (step === 1 || step === 0 && !v.narrow)
  const turns = (d, step) => d.cut && (step === 1 || step === 2)
  const rowed = (d, step, v) => step === 2 || pours(d, step, v) || turns(d, step) ? 1 : 0
  const drift = (d, s, v) => {
    const a = Math.floor(s.step)
    return s.still ? 0 : (lerp(rowed(d, a, v), rowed(d, Math.ceil(s.step), v), s.step - a) - rowed(d, v.now.step, v)) * 58
  }

  const fallen = (d, s) => {
    const trip = s.step === 0 && d.trips[s.look]
    if (!trip?.lost) return null
    const [from, to] = [d.stops[trip.lost.leg].name, d.stops[trip.lost.leg + 1].name], spent = sum(trip.parts)
    return {
      sign: { state: 'short', word: 'Lost ship', brief: `Lost after ${from}`, figure: cr(-trip.lost.value), note: `Trip ${trip.i + 1}, between ${from} and ${to}.`, open: ['ship', 'Every lost ship'] },
      say: `The ship was worth ${cr(trip.lost.value)}. ${spent < 0 ? `What it had spent on the trip, ${cr(G.snap(-spent, 100))}, is gone too.` : `It was ${cr(G.snap(spent, 100))} ahead when it was lost.`}`,
    }
  }

  for (const job of L.jobs.filter(job => stories[job.id])) {
    const d = studied(job.id), f = facts(d), story = stories[job.id](f, d), marked = books(d, { m: ones, water: 0, cut: 0 }).rows.map(row => [row.name, limit(row, job)])
    const fell = d.trips.filter(trip => trip.lost).map(trip => trip.i), paid = d.spots.filter(spot => spot.total), single = G.settle([...paid.map(spot => spot.total), -job.wrecks].map(total => total / job.trips))
    const helpless = marked.filter(([, said]) => said === 'never').map(([name]) => name), names = ['Every trip', 'The average trip', 'What changes it', ...(d.cut ? ['Three ways out'] : [])]
    G.figure(`job-${job.id}`, {
      claim: story.claim,
      rule: ['405'],
      state: { step: 0, run: 1, water: 0, cut: 0, m: ones, real: L.job.places, still: 0, look: -1 },
      rest: { step: d.cut ? 3 : 0, still: 0 },
      ...(story.card && { order: story.card }),
      enter: () => d.cut ? G.walk(2, 3, 2200).map(stage => ({ ...stage, set: { ...stage.set, still: 1 } })) : [{ set: { run: 0 }, ms: 0 }, { set: { run: 1 }, ms: 3000, ease: flat }],
      pick: {
        step: (now, value) => [
          ...(value === 3 && now.cut ? [{ set: { cut: 0, m: ones }, ms: 500 }] : []),
          { set: { step: value, run: 1, m: ones, real: L.job.places, look: -1 }, ms: 500 + 900 * Math.abs(value - now.step) + (value === 3 ? 700 : 0), ease: flat },
        ],
        water: (now, on) => ({ set: { water: on ? 1 : 0 }, ms: 900 }),
        cut: (now, on) => ({ set: { cut: on ? 1 : 0 }, ms: 900 }),
      },
      press: { reset: () => ({ m: ones, water: 0, cut: 0 }) },
      tap: { open: (now, id) => { location.hash = `job-${id}` }, lost: (now, i) => ({ set: { look: now.look !== Number(i) ? Number(i) : fell.length > 1 ? fell[(fell.indexOf(now.look) + 1) % fell.length] : -1 }, ms: 0 }) },
      draw(s, v) {
        const p = plan(d, v), t0 = table(d, p, s), dim = lerp(1, 0.2, part(s.step, 0, 0.6)) * (1 - part(s.step, 1, 1.3)) * (1 - 0.5 * s.cut)
        return { h: p.h, body: G.group([
          ground(d, p, s), railway(d, p, s),
          dim > 0 && G.group(crowd(d, p, s), { fade: dim, k: 'crowd' }),
          heights(d, p, s), counts(d, p, s), average(d, p, s, t0), ending(d, p, s), levers(d, p, s, t0), options(d, p, s, v),
        ], { x: 0, y: drift(d, s, v), k: 'all' }) }
      },
      grab: {
        m: (now, { x }, kind, v) => { const { x0, unit } = table(d, plan(d, v), now); return dragged(now, kind, (x - x0) / unit, d) },
        real: (now, { x }, _, v) => ({ real: clamp(Math.round((x - 14) / deck(plan(d, v)).slots.each), 0, L.job.places) }),
      },
      nudge: {
        m: (now, { by }, kind) => dragged(now, kind, (kind === 'given' ? now.water : now.m[kind]) + by * (kind === 'ships' ? 1 / job.lost.length : 0.05), d),
        real: (now, { by }) => ({ real: clamp(now.real + by, 0, L.job.places) }),
      },
      controls: (s, v) => [
        { kind: 'steps', key: 'step', label: job.name, names },
        pours(d, s.step, v) && { kind: 'switch', key: 'water', label: `Price the water at ${cr(L.supply.price)}` },
        turns(d, s.step) && { kind: 'switch', key: 'cut', label: 'Turn back at Borealis' },
        s.step === 2 && { kind: 'press', name: 'reset', label: d.cut && v.narrow ? 'Reset' : 'Back to this week', off: !moved(s) },
      ],
      say: s => fallen(d, s)?.say ?? (typeof story.say[s.step] === 'function' ? story.say[s.step](s) : story.say[s.step]),
      sign: (s, v) => {
        const gone = fallen(d, s)
        if (gone) return gone.sign
        if (s.step !== 2 || !moved(s)) return story.order(s, v)
        const { result } = books(d, s), pays = result >= 0
        return {
          state: pays ? 'grown' : 'short', word: pays ? 'Would pay' : f.net < 0 ? 'Still loses' : 'Would lose', figure: signed(result, v),
          note: `A week, projected. ${n(result / job.ships)} ${pays ? 'a ship' : 'lost per ship'}.`,
        }
      },
      table: () => ({
        head: ['Stop', 'What', 'Week', 'One trip'],
        rows: [...paid.map((spot, i) => [spot.leg != null ? `${d.stops[spot.leg].name} to ${d.stops[spot.leg + 1].name}` : spot.place, spot.name, cr(spot.total), cr(single[i])]),
          ...(job.wrecks ? [['', wrecked(job.lost.length), cr(-job.wrecks), cr(single.at(-1))]] : []),
          [G.count(job.trips, 'trip'), 'Net income', cr(f.net), cr(G.snap(f.per, 1))],
          ...(d.given ? [['', `Net income with water at ${cr(L.supply.price)}`, cr(f.watered), cr(G.snap(f.watered / job.trips, 1))]] : []),
          ['', 'Trips home ahead', f.ahead, ''], ['', 'Trips home behind', job.trips - job.lost.length - f.ahead, ''],
          ...d.leave.flatMap((_, i) => d.leave[i] ? [[d.stops[i].name, 'Trips that leave ahead', parseInt(d.leave[i]), '']] : []),
          ...marked.filter(([, said]) => said !== 'never').map(([name, said]) => [f.net < 0 ? 'Pays from' : 'Pays until', name, said, '']),
          ...(helpless.length ? [['Not enough alone', G.list(helpless), 'never', '']] : []),
          ...L.room.filter(room => room.job === job.id).map(room => ['Projected', `${room.ships} more ships at ${cr(room.each)}`, cr(room.ships * room.each), '']),
          ['', 'Worst trip home', '', cr(f.low)], ['', 'Middle trip', '', cr(G.snap(f.usual, 1))], ['', 'Best trip', '', cr(f.top)],
          ...(d.cut ? [
            [`Borealis to ${d.stops[0].name}`, 'Fuel, turning back', cr(job.short.home), cr(G.snap(d.cut.home, 1))],
            ['Projected', 'Turn back at Borealis', cr(turned), cr(G.snap(turned / job.trips, 1))],
            ['Projected', `Closed, ${L.job.found} ships on Freight at ${cr(L.room.at(-1).each)}`, cr(L.job.closed), ''],
            ['Projected', `It is part of moving ${places.length} ships`, cr(sum(places)), ''],
            ['Projected', 'Close it, if no ship had been lost', cr(spared(job.id)), ''],
            ['Projected', `Close ${both}, if no ship had been lost`, cr(sum(L.close, spared)), ''],
            ['Open places', `${L.room.map(room => `${room.ships} on ${jobs[room.job].name}`).join(', ')}`, L.job.places, ''],
            ['Other free ships', `${jobs.idle.ships} without a job, ${jobs.vega.ships} from Vega`, L.job.others, ''],
            ['Closing wins from', `${L.job.others} + ${L.job.needed - L.job.others} places`, L.job.needed, ''],
          ] : [])],
      }),
    })
  }
}
