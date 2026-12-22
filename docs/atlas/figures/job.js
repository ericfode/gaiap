{
  const { G } = globalThis
  const { h, cr, num, clamp, range, sum, lantern: L } = G

  const tones = { sales: 'trade', goods: 'goods', fuel: 'ink', fees: 'soft', repairs: 'soft', given: 'goods-edge', ships: 'short' }
  const common = { sales: 'Sales', fees: 'Fees', repairs: 'Repairs' }
  const ease = t => t * t * (3 - 2 * t)
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const flat = t => t
  const each = (centi, trips) => num(centi / trips / 100, { sign: true })
  const memo = make => {
    const kept = new Map()
    return (...keys) => {
      const key = keys.join('|')
      if (!kept.has(key)) kept.set(key, make(...keys))
      return kept.get(key)
    }
  }

  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))
  const [open] = L.room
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
    const d = { job, stops, spots, trips, water, given, mean, loss: job.wrecks / job.trips, cut: null, most: Math.max(...stops.map(stop => stop.count)) }
    if (job.short) {
      const last = spots.findIndex(spot => spot.leg === job.short.stops - 1)
      const kept = spots.slice(0, last)
      d.cut = { last, spots: [...kept, { ...spots[last], total: job.short.home }], v: sum(mean.slice(0, last)), home: job.short.home / job.trips, u: spots[last].from, to: spots[last].to }
    }
    const heights = [0, 1].flatMap(share => [mean, ...trips.filter(trip => !trip.lost).map(trip => trip.parts)].flatMap(parts => trace(spots, priced(d, parts, share)).map(p => p[1])))
    heights.push(sum(mean) - d.loss)
    const low = Math.min(...heights), high = Math.max(...heights), pad = (high - low) * 0.04
    return { ...d, low: low - pad, high: high + pad }
  })

  const plan = (d, v) => {
    if (v.w < 640) {
      const side = 126, long = 500, from = side, to = v.w - 8
      return {
        tall: true, w: v.w, S: x => from + (x - d.low) / (d.high - d.low) * (to - from), U: u => 6 + u * long,
        get at() { return (u, x) => [this.S(x), this.U(u)] },
        dot: 6.2, ends: long + 18, room: 104, from, to, h: long + 146,
      }
    }
    const side = v.wide ? 270 : 176, long = v.w - side, high = v.wide ? 366 : 320, from = 10, to = from + high
    return {
      tall: false, w: v.w, S: x => from + (d.high - x) / (d.high - d.low) * high, U: u => u * long,
      get at() { return (u, x) => [this.U(u), this.S(x)] },
      dot: v.wide ? 7.6 : 6.2, ends: long + 14, room: side - 26, from, to, h: to + 128 + Math.max(0, d.most - 3) * 19,
    }
  }

  const drawn = points => points.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join('')

  const seats = (d, p, share) => {
    const ends = d.trips.filter(trip => !trip.lost).map(trip => ({ i: trip.i, end: sum(priced(d, trip.parts, share)) }))
    const rows = Map.groupBy(ends.toSorted((a, b) => a.end - b.end), ({ end }) => Math.round((p.S(end) - p.from) / p.dot))
    const crowded = Math.max(...[...rows.values()].map(row => row.length)), gap = Math.min(p.dot, p.room / crowded)
    return new Map([...rows].flatMap(([row, list]) => list.map(({ i, end }, n) => {
      const across = p.from + row * p.dot, along = p.ends + n * gap
      return [i, { end, x: p.tall ? across : along, y: p.tall ? along : across }]
    })))
  }

  const lag = trip => trip.i * 0.618 % 1 * 0.34
  const crowd = (d, p, s) => {
    const seat = seats(d, p, s.water), lanes = {}, dots = [], falls = []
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
        falls.push(G.rule(x, y, p.tall ? lerp(x, p.from, fall) : x, p.tall ? y : lerp(y, p.to, fall), { tone: 'short', size: 3 }), G.icon('burst', x, y, 26 * Math.min(1, fall * 3 + 0.3), { tone: 'short' }))
      }
    }
    return [
      Object.entries(lanes).toSorted(([a], [b]) => a < b ? -1 : 1).map(([k, lines]) => G.shape(lines.join(''), { line: k.split('-')[0], size: 1.3, fade: 0.36, k })),
      h`<g data-k="dots" opacity="${1 - part(s.step, 0, 0.5)}">${dots}</g>`, falls,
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
    const fade = 1 - part(s.step, 1, 1.3), bright = part(s.step, 0.5, 1), y = p.to + 24
    const gone = u => d.cut && u > d.cut.u + 0.01 ? 1 - 0.75 * s.cut : 1
    const told = spot => `${spot.name} ${each(spot.kind === 'given' ? d.given * s.water : spot.total, d.job.trips)}`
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
      ] : [
        G.stop(mid, y, { wide: long, r: 9, size: 4.5 }),
        G.text(x, y + 34, stop.name, { size: 17, weight: 700, at: 'middle' }),
        G.group(said.map((text, n) => G.text(x, y + 55 + n * 19, text, { size: 15, weight: 600, at: 'middle' })), { fade: bright }),
      ], { fade: gone(stop.from) })
    })
    const legs = d.spots.filter(spot => spot.leg != null && spot.total).map(spot => {
      const mid = (p.U(spot.from) + p.U(spot.to)) / 2, left = spans[spot.leg].right, right = spans[spot.leg + 1].left
      const text = [told(spot), each(spot.total, d.job.trips)], half = G.width(text[0], 15, 600) / 2 + 9
      return p.tall ? G.text(32, mid + 5, text[0], { size: 14, weight: 600, fade: gone(spot.from) })
        : G.text(right - left < half * 2 ? (left + right) / 2 : clamp(mid, left + half, right - half), y + 33, text, { size: 15, weight: 600, at: 'middle', room: right - left - 14, fade: gone(spot.from) })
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
  const slab = (x, y, w, high) => [[x, y], [x + w, y], [x + w, y + high], [x, y + high]]
  const solid = (corners, o) => G.shape(`${drawn(corners)}Z`, o)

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
    if (d.job.wrecks && s.cut < 0.5) rows.ships = { kind: 'ships', total: -d.job.wrecks, names: new Set(['Lost ships']), pieces: [{ j: 'ships', total: -d.job.wrecks }] }
    const now = kind => kind === 'given' ? s.water : s.m[kind]
    const list = Object.values(rows), result = sum(list, row => row.total * now(row.kind))
    return {
      result,
      rows: list.toSorted((a, b) => (b.kind === 'sales') - (a.kind === 'sales') || Math.abs(b.total) - Math.abs(a.total))
        .map(row => ({ ...row, now: now(row.kind), name: row.names.size === 1 ? [...row.names][0] : common[row.kind], even: now(row.kind) - result / row.total })),
    }
  }

  const most = 2.4
  const table = (d, p, s) => {
    const { rows, result } = books(d, s)
    const top = p.tall ? 26 : 40, room = p.h - top - 4, head = p.tall ? 30 : 0, least = p.tall ? 74 : 56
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
    if (grown <= 0) return null
    const parts = priced(d, d.mean, s.water), after = j => d.cut && j >= d.cut.last
    const goals = new Map(t0.rows.flatMap(row => {
      let y = row.mid - row.thick / 2
      return row.pieces.map(({ j, total }) => {
        const high = row.thick * total / row.total, from = y
        y += high
        return [j, slab(t0.x0, from, Math.max(0.5, t0.unit * row.now), high)]
      })
    }))
    const fly = (corners, j) => {
      const goal = goals.get(j)
      return goal ? corners.map(([x, y], n) => [lerp(x, goal[n][0], t), lerp(y, goal[n][1], t)]) : corners
    }
    let v = 0
    const pieces = d.spots.map((spot, j) => {
      const from = v
      v += parts[j]
      const [a, b] = spot.at != null ? [[spot.at, from], [spot.at, v]] : [[spot.from, from], [spot.to, v]]
      const reach = part(grown, a[0], Math.max(b[0], a[0] + 0.03))
      if (reach <= 0 || !spot.total && spot.kind !== 'given') return null
      const dropped = s.cut * after(j), gone = goals.has(j) ? 1 : 1 - t
      return solid(fly(beam(p.at(...a), p.at(lerp(a[0], b[0], reach), lerp(a[1], b[1], reach)), spot.at != null ? 13 : 8), dropped > 0.5 ? null : j), { ...look(spot.kind), fade: (1 - 0.8 * dropped) * (dropped ? 1 - t : gone), k: `piece-${j}` })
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
      d.loss > 0 && G.group(solid(fly(beam(spot(v), spot(v - d.loss), 13), 'ships'), { fill: 'short' }), { fade: part(s.step, 0.9, 1) * (1 - s.cut), k: 'ships' }),
      d.cut && s.cut > 0 && [
        solid(fly(beam(p.at(d.cut.u, d.cut.v), home, 8), d.cut.last), { fill: 'ink', k: 'home' }),
        G.group([
          G.shape(drawn([home, p.at(1, d.cut.v + d.cut.home)]), { line: 'ink', size: 3, dash: '1 8' }),
          G.stop(...home, { r: 8, size: 4 }),
          p.tall ? null : G.text(home[0], home[1] - 18, 'Aurora', { size: 16, weight: 700, at: 'middle' }),
        ], { fade: s.cut * thin }),
      ],
    ]
  }

  const ending = (d, p, s) => {
    const fade = part(s.step, 0.85, 1) * (1 - part(s.step, 1, 1.25))
    if (fade <= 0) return null
    const net = lerp(sum(priced(d, d.mean, s.water)) - d.loss, d.cut ? d.cut.v + d.cut.home : 0, s.cut)
    const said = num(net / 100, { sign: true }), tone = net < 0 ? 'short' : 'ink'
    const lost = d.loss > 0 && s.cut < 0.5 && `Lost ships ${num(-d.loss / 100)}`
    if (p.tall) return G.group([
      lost && G.text(0, p.ends + 12, lost, { size: 14, weight: 700, tone: 'short' }),
      G.text(0, p.ends + 74, said, { size: 44, weight: 800, tone }),
      G.text(0, p.ends + 98, 'a trip', { size: 16, weight: 600 }),
    ], { fade, k: 'ending' })
    const x = p.ends + 26, y = clamp(p.S(net) + 14, p.from + 40, p.to - 46)
    return G.group([
      G.text(x, y, said, { size: 48, weight: 800, tone }),
      G.text(x, y + 25, 'a trip', { size: 18, weight: 600 }),
      lost && G.text(x, y + 49, lost, { size: 15, weight: 700, tone: 'short' }),
    ], { fade, k: 'ending' })
  }

  const counts = (d, p, s) => {
    const fade = part(s.run, 0.8, 1) * (1 - part(s.step, 0, 0.4))
    if (fade <= 0) return null
    const ends = d.trips.filter(trip => !trip.lost).map(trip => sum(priced(d, trip.parts, s.water)))
    const ahead = ends.filter(x => x > 0).length, lost = d.job.lost.length
    const pair = (x, y, at, count, words, tone) => [G.text(x, y, num(count), { size: 44, weight: 800, at, tone }), G.text(x, y + 22, words, { size: 15, weight: 600, at })]
    const never = lost > 0 && `${G.word(lost)} never came home`
    return G.group(p.tall ? [
      pair(p.w, p.h - 30, 'end', ahead, 'came home ahead', 'trade'),
      pair(0, p.h - 30 - (lost ? 20 : 0), 'start', ends.length - ahead, 'behind', 'short'),
      never && G.text(0, p.h - 8, never, { size: 14, weight: 600, tone: 'short' }),
    ] : [
      pair(p.w, p.from + 36, 'end', ahead, 'came home ahead', 'trade'),
      pair(p.w, p.to + 14, 'end', ends.length - ahead, 'came home behind', 'short'),
      never && G.text(p.w, p.to + 57, never, { size: 15, weight: 600, at: 'end', tone: 'short' }),
    ], { fade, k: 'counts' })
  }

  const limit = ({ kind, even }, job, pays) => {
    if (kind === 'given') return even < 0 ? 'any price' : `${cr(Math.ceil(even * L.supply.price))} each`
    if (even < 0) return 'never'
    if (kind === 'ships') return `${G.word(pays ? Math.floor(even * job.lost.length) : Math.floor(even * job.lost.length))} lost`
    if (even > 2) return `${even >= 10 ? num(even) : even.toFixed(1)} times`
    const by = Math.round((even - 1) * 100)
    return by < 0 ? `${-by}% lower` : `${by}% higher`
  }

  const levers = (d, p, s, t0) => {
    const fade = part(s.step, 1.6, 2)
    if (fade <= 0) return null
    const { x0, unit, rows, result, top, end } = t0, now = x0 + unit, edge = x0 + unit * most, pays = result >= 0
    return G.group([
      !p.tall && G.rule(x0, top, x0, end, { tone: 'ink', size: 2 }),
      G.text(now, p.tall ? 13 : 22, 'this week', { size: 14, weight: 700, at: 'middle' }),
      G.text(p.w, p.tall ? 13 : 22, pays ? 'pays until' : 'pays from', { size: 14, weight: 700, at: 'end' }),
      rows.map(row => {
        const { from, mid, thick, kind, total, even } = row, x = x0 + unit * row.now, half = Math.max(17, thick / 2 + 5)
        const said = limit(row, d.job, pays), y = mid - thick / 2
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
          G.knob(x, mid, { r: 14, grab: `m:${kind}`, label: name, said: kind === 'given' ? value : `${Math.round(row.now * 100)} percent of this week, ${value}`, now: Math.round(row.now * 100), low: 0, high: most * 100 }),
        ]
      }),
    ], { fade, k: 'levers' })
  }

  const ones = { sales: 1, goods: 1, fuel: 1, fees: 1, repairs: 1, ships: 1 }
  const moved = s => Boolean(s.water || s.cut || Object.values(s.m).some(x => x !== 1))
  const dragged = (now, kind, value, d) => {
    if (kind === 'given') return { water: clamp(G.snap(value, 0.05), 0, most) }
    const step = kind === 'ships' ? 1 / d.job.lost.length : 0.05
    return { m: { ...now.m, [kind]: clamp(G.snap(value, step), 0, Math.floor(most / step) * step) } }
  }

  const facts = d => {
    const { job } = d, live = d.trips.filter(trip => !trip.lost), ends = live.map(trip => trip.end).toSorted((a, b) => a - b)
    const net = job.back - job.out - job.wrecks
    const late = d.spots.findIndex(spot => spot.name === 'Late')
    return {
      late: late < 0 ? 0 : live.filter(trip => trip.end <= 0 && trip.parts[late]).length,
      early: d.cut ? d.trips.filter(trip => sum(trip.parts.slice(0, d.cut.last)) > 0).length : 0,
      net, per: net / job.trips, low: ends[0], usual: ends[ends.length >> 1], top: ends.at(-1),
      ahead: ends.filter(x => x > 0).length, deep: Math.min(...trace(d.spots, d.mean).map(q => q[1])),
      watered: net + d.given, total: kind => Math.abs(sum(d.spots.filter(spot => spot.kind === kind), spot => spot.total)),
    }
  }
  const n = centi => num(Math.abs(centi) / 100)
  const stories = {
    exchange: (f, d) => ({
      claim: `Exchange puts up ${n(f.deep)} a trip and brings home ${n(f.per)}`,
      say: [
        'Every line is one trip. It sinks while the ship buys ore, fuel and work, and jumps when the plate sells at Aurora.',
        `The average trip is ${n(f.deep)} down before it sells anything. One lost ship costs every trip another ${n(d.loss)}.`,
        'Each bar is this week’s money, each thick mark is where Exchange stops paying. The price of plate has the least room.',
      ],
    }),
    guests: (f, d) => ({
      claim: 'Guests pays on nearly every trip, with water it never paid for',
      say: [
        s => `${s.water ? 'With the water paid for, more trips slip under.' : 'Nearly every trip comes home ahead.'} Aurora’s rooms and bar bring in all of it.`,
        `The water at Quarry costs nothing here, because Deep ice mined it. Priced, the average trip keeps ${n(f.watered / d.job.trips)} instead of ${n(f.per)}.`,
        `Guests would still pay with water at ${cr(Math.floor(f.net / L.supply.units))} each. That is the most it should ever pay for it.`,
      ],
    }),
    salvage: f => ({
      claim: 'One wreck made most of Salvage’s week',
      say: [
        `A single wreck brought home ${n(f.top)}. Most of the other trips did not even earn back their fuel.`,
        `The average trip looks good. The usual trip comes home ${n(f.usual)} behind. Do not plan next week on the average.`,
        'Scrap could fetch a third less and Salvage would still pay. But that mark rests on one lucky find.',
      ],
    }),
    freight: (f, d) => ({
      claim: 'Freight earns a little on almost every trip',
      say: [
        `${f.ahead} of ${d.job.trips} trips came home ahead, none of them by much. ${G.capital(G.word(f.late))} of the ${d.job.trips - f.ahead} that did not were late.`,
        `Fuel eats ${Math.round(f.total('fuel') / f.total('sales') * 100)}% of every fare. Late deliveries cost ${cr(246515)} in the week.`,
        'The fare is the mark to watch. Fuel could cost three quarters more before Freight stops paying.',
      ],
    }),
    ice: (f, d) => ({
      claim: 'Deep ice pays as soon as its water has a price',
      say: [
        s => s.water ? `Same trips, same week. The ${n(L.supply.units / d.job.trips * 100)} water each trip hands to Guests now counts at ${cr(L.supply.price)} apiece.`
          : `${d.job.trips - f.ahead} of ${d.job.trips} trips come home behind. At the last stop each one hands ${n(L.supply.units / d.job.trips * 100)} water to Guests, and the books say zero.`,
        `Price that water at what Guests would pay a stranger, and the average trip ends ${n(f.watered / d.job.trips)} ahead instead of ${n(f.per)} behind.`,
        `Deep ice pays from ${cr(Math.ceil(-f.net / L.supply.units))} a water. A stranger would charge Guests ${cr(L.supply.price)}, so mining is the cheaper way.`,
      ],
    }),
    vega: (f, d) => ({
      claim: 'Vega burns nine thousand to bring home six',
      say: [
        `Only ${G.word(f.ahead)} of ${d.job.trips} trips came home ahead. This is no run of bad luck.`,
        'Three hundred of fuel, two hundred of ore. There is nothing else on this trip to improve.',
        'Ore would have to sell for half as much again, or the fuel cost a third less.',
      ],
    }),
    outer: (f, d) => ({
      claim: 'Outer run pays as far as Borealis',
      opens: { order: () => ({ does: `Close ${G.list(L.close.map(id => jobs[id].name))}`, why: `${G.capital(G.word(f.ahead))} of ${d.job.trips} trips came home ahead.`, gain: -sum(L.close, id => jobs[id].net), each: 'a week', sure: true }) },
      say: [
        `${f.early} of ${d.job.trips} trips are ahead when they leave Borealis. Only ${G.word(f.ahead)} are still ahead at home, and two ships never came back.`,
        s => s.cut ? `Turn back at Borealis and the average trip brings home ${n(d.cut.v + d.cut.home)}. The loss stops, and ${d.job.ships} ships are free to earn more elsewhere.`
          : `The average trip leaves Borealis ${n(d.cut.v)} ahead. Far Reach costs ${n(d.cut.v - sum(d.mean))} more than it sells, before the two lost ships.`,
        s => s.cut ? 'Without Far Reach the job stands on its own. The margin is thin, so watch the price at Borealis.' : 'Free fuel would not save it. Losing no ships would not save it. Prices would have to more than double. The route is the problem.',
      ],
    }),
  }

  for (const job of L.jobs.filter(job => stories[job.id])) {
    const d = studied(job.id), f = facts(d), story = stories[job.id](f, d)
    G.figure(`job-${job.id}`, {
      claim: story.claim,
      rule: ['400', '505'],
      state: { step: 0, run: 1, water: 0, cut: 0, m: ones },
      ...story.opens,
      enter: () => [{ set: { run: 0 }, ms: 0 }, { set: { run: 1 }, ms: 4600, ease: flat }],
      pick: {
        step: (now, value) => ({ set: { step: value, run: 1, m: ones }, ms: 500 + 900 * Math.abs(value - now.step), ease: flat }),
        water: (now, on) => ({ set: { water: on ? 1 : 0 }, ms: 900 }),
        cut: (now, on) => ({ set: { cut: on ? 1 : 0 }, ms: 900 }),
      },
      press: { reset: () => ({ m: ones, water: 0, cut: 0 }) },
      draw(s, v) {
        const p = plan(d, v), t0 = table(d, p, s), dim = lerp(1, 0.2, part(s.step, 0, 0.6)) * (1 - part(s.step, 1, 1.3)) * (1 - 0.5 * s.cut)
        return { h: p.h, body: [
          ground(d, p, s), railway(d, p, s),
          dim > 0 && G.group(crowd(d, p, s), { fade: dim, k: 'crowd' }),
          heights(d, p, s), counts(d, p, s), average(d, p, s, t0), ending(d, p, s), levers(d, p, s, t0),
        ] }
      },
      grab: { m: (now, { x }, kind, v) => { const { x0, unit } = table(d, plan(d, v), now); return dragged(now, kind, (x - x0) / unit, d) } },
      nudge: { m: (now, { by }, kind) => dragged(now, kind, (kind === 'given' ? now.water : now.m[kind]) + by * (kind === 'ships' ? 1 / job.lost.length : 0.05), d) },
      controls: s => [
        { kind: 'steps', key: 'step', label: job.name, names: ['Every trip', 'The average trip', 'What would change it'] },
        d.water >= 0 && s.step < 2 && { kind: 'switch', key: 'water', label: `Price the water at ${cr(L.supply.price)}` },
        d.cut && s.step > 0 && { kind: 'switch', key: 'cut', label: 'Turn back at Borealis' },
        s.step === 2 && { kind: 'press', name: 'reset', label: 'Back to this week', off: !moved(s) },
      ],
      say: s => typeof story.say[s.step] === 'function' ? story.say[s.step](s) : story.say[s.step],
      sign: s => {
        const { result } = books(d, s), pays = result >= 0, room = L.room.find(room => room.job === job.id)
        const words = pays ? ['Pays', 'Would pay'] : f.net < 0 ? ['Loses', 'Still loses'] : ['Loses', 'Would lose']
        return {
          state: pays ? 'grown' : 'short', word: words[Number(moved(s))], figure: cr(G.snap(result, 100)),
          note: `${n(result / job.ships)} ${pays ? 'a ship' : 'lost per ship'}.${room ? pays && !moved(s) ? ` Room for ${room.ships} more, at about ${n(room.each)} each.` : '' : ` ${jobs[open.job].name} has room for ${open.ships}, at about ${n(open.each)} each.`}`,
        }
      },
      table: () => ({
        head: ['Stop', 'What', 'Week', 'One trip'],
        rows: [...d.spots.filter(spot => spot.total).map(spot => [spot.leg != null ? `${d.stops[spot.leg].name} to ${d.stops[spot.leg + 1].name}` : spot.place, spot.name, cr(spot.total), cr(G.snap(spot.total / job.trips, 1))]),
          ...(job.wrecks ? [['', 'Lost ships', cr(-job.wrecks), cr(G.snap(-d.loss, 1))]] : []),
          [G.count(job.trips, 'trip'), 'Result', cr(f.net), cr(G.snap(f.per, 1))],
          ['', 'Worst trip home', '', cr(f.low)], ['', 'Middle trip', '', cr(f.usual)], ['', 'Best trip', '', cr(f.top)]],
      }),
    })
  }
}
