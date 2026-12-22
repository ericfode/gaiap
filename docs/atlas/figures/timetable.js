{
  const { G } = globalThis
  const { gaiap, cr } = G
  const trip = 180, stop = 480, close = 630, latest = 420, tick = 15, apart = 60
  const deadline = stop - trip, quarry = 0, foundry = trip, seller = 2 * trip
  const receipts = 8000, price = 6000

  const clock = m => `${Math.floor(m / 60)}:${String(m % 60).padStart(2, '0')}`
  const lasts = m => m % 60 ? `${m} min` : G.count(m / 60, 'hour')
  const settle = m => G.snap(m, tick)

  const times = s => {
    const back = s.first + 2 * trip, lands = s.second + trip
    return { back, lands, early: s.ours ? Math.max(0, back - s.second) : 0, late: Math.max(0, lands - stop) }
  }
  const judge = s => {
    const exact = { pilot: Math.floor((deadline - s.first) / (2 * trip)) + 1, ore: 2, offer: 1, hauler: times(s).late ? 0 : 1 }
    const claims = ['pilot', 'ore', s.ours ? 'pilot' : 'hauler', s.from ? 'offer' : 'ore'].map(resource => ({ resource, units: 1 }))
    return gaiap.assess(key => ({ exactCount: { quantity: exact[key] } }), claims, 0, [gaiap.step({ collections: receipts, replacement: s.from ? price : 0 })])
  }
  const works = s => judge(s).verdict !== 'physicallyShort'

  const firstTrip = s => [[s.first, quarry], [s.first + trip, foundry]]
  const secondTrip = s => [[s.second, s.from], [s.second + trip, foundry]]
  const pilotPath = s => [[0, quarry], ...firstTrip(s), ...s.ours ? [[s.first + 2 * trip, s.from]] : [], ...s.ours && !times(s).early ? secondTrip(s) : []]
  const until = (path, t) => path.flatMap(([at, lane], i) => {
    if (at <= t) return [[at, lane]]
    const [left, was] = path[i - 1] ?? [at, lane]
    return left < t ? [[t, was + (lane - was) * (t - left) / (at - left)]] : []
  })
  const after = (path, t) => [until(path, t).at(-1) ?? path[0], ...path.filter(([at]) => at > t)]

  const frame = v => {
    const upright = v.w < 520, top = upright ? 74 : 78
    const px = upright ? Math.min(0.85, (v.w - 90) / seller) : Math.min(0.97, (v.w - 146) / close)
    const left = upright ? (v.w + 26 - seller * px) / 2 : 134
    const at = (t, lane) => upright ? [left + lane * px, top + t * px] : [left + t * px, top + lane * px]
    return {
      upright, px, at, way: upright ? 'v' : 'h',
      end: upright ? close : (v.w - left - 2) / px,
      read: p => settle((upright ? p.y - top : p.x - left) / px),
      h: upright ? top + close * px + 12 : top + seller * px + 34,
    }
  }

  const line = (f, a, b, look) => G.rule(...f.at(...a), ...f.at(...b), look)
  const ore = (f, path, look) => G.track(path.map(p => f.at(...p)), { tone: 'goods', size: 9, cap: 'butt', ...look })
  const thread = (f, path, by = 0) => G.shape(G.path(path.map(p => f.at(...p)), { r: 4, by }).d, { line: 'ink', size: 3, cap: 'butt' })
  const note = (f, [t, lane], [dx, dy], text, look) => {
    const [x, y] = f.at(t, lane)
    return G.text(x + dx, y + dy, text, { size: 15, weight: 700, mid: true, halo: true, ...look })
  }

  const hour = (f, t, strong) => note(f, [t, quarry], f.upright ? [-26, 0] : [0, -43], clock(t),
    { size: 14, weight: strong ? 800 : 500, tone: strong ? 'ink' : 'soft', at: f.upright ? 'end' : 'middle', halo: false })
  const hours = f => G.range(Math.floor(f.end / 60) + 1).map(i => [
    line(f, [i * 60, quarry], [i * 60, seller]),
    i % 2 === 0 && i * 60 <= stop && hour(f, i * 60, i * 60 === stop),
  ])

  const places = f => [
    [quarry, 'Quarry', '2 batches ready', '2 ready'], [foundry, 'Foundry', `needs 2 by ${clock(stop)}`, 'needs 2'], [seller, 'Seller', '1 for sale', '1 for sale'],
  ].map(([lane, name, also, short]) => {
    const [x, y] = f.at(0, lane)
    return f.upright
      ? [G.text(x, 18, name, { size: 15, weight: 700, at: 'middle' }), G.text(x, 38, short, { size: 14, tone: 'soft', at: 'middle' })]
      : [G.text(0, y - 3, name, { size: 17, weight: 700 }), G.text(0, y + 16, also, { size: 14, tone: 'soft' })]
  })

  const lanes = (f, s, own) => [
    [quarry, seller].map(lane => line(f, [0, lane], [f.end, lane], { tone: 'soft', size: 2 })),
    line(f, [0, foundry], [works(s) ? f.end : stop, foundry], { tone: 'ink', size: 6 }),
    ore(f, [[0, own ? seller : quarry], [f.end, own ? seller : quarry]], { size: 4 }),
    ore(f, [[0, quarry], [s.first, quarry]], { size: 4 }),
    ore(f, [[0, s.from], [s.second, s.from]], { size: 4 }),
  ]

  const wall = (f, s, side) => {
    const open = works(s), word = open ? 'runs on' : 'stops', past = 15 / f.px
    const look = { tone: 'ink', size: open ? 3 : 8 }
    return [
      line(f, [stop, -past], [stop, open ? foundry - 22 : seller + past], look),
      open && line(f, [stop, foundry + 22], [stop, seller + past], look),
      f.upright
        ? note(f, [stop, foundry], [22 * side, -15], [`Foundry ${word}`, G.capital(word)], { size: 14, at: side > 0 ? 'start' : 'end', halo: false, room: trip * f.px - 30 })
        : note(f, [stop, quarry], [0, -65], `Foundry ${word}`, { at: 'middle' }),
    ]
  }

  const flights = (f, s) => {
    const cut = times(s).early ? -1 : stop
    const solid = until(secondTrip(s), cut), paper = after(secondTrip(s), cut)
    const [waiting, , , away] = until(pilotPath(s), stop)
    return [
      thread(f, [waiting, firstTrip(s)[0]]),
      away && thread(f, [firstTrip(s)[1], away]),
      ore(f, firstTrip(s)), thread(f, firstTrip(s), 9.5),
      paper.length > 1 && ore(f, paper, { tone: 'goods-edge', style: 'planned' }),
      solid.length > 1 && [ore(f, solid), s.ours && thread(f, solid, 9.5)],
    ]
  }

  const batch = ([x, y], here) => [
    G.box(x - 18, y - 18, 36, 36, { r: 8, ...here ? { fill: 'goods', line: 'goods-edge', size: 1.5 } : { fill: 'ground', line: 'short', dash: '6 5', size: 3 } }),
    G.icon('ore', x, y, 22, { tone: here ? 'on-goods' : 'short' }),
  ]
  const pilot = ([x, y]) => [G.dot(x, y, 15, { fill: 'short' }), G.icon('person', x, y, 17, { tone: 'ground' })]

  const clash = (f, s, side) => {
    const spot = until(pilotPath(s), s.second).at(-1)
    const outbound = !s.from && s.second < s.first + trip
    const shift = outbound ? 24 : Math.max(22, 74 - times(s).early * f.px)
    const room = s.second * f.px - shift - (s.from || outbound ? 0 : s.first * f.px + 76)
    const words = room > 128 && !f.upright ? `At ${clock(settle(s.second))} the pilot\nis still here` : 'The pilot is\nstill here'
    return [
      line(f, [s.second, s.from], spot, { tone: 'short', size: 4 }),
      pilot(f.at(...spot)),
      f.upright ? note(f, [s.second, foundry], [22 * side, 0], words, { tone: 'short', at: side > 0 ? 'start' : 'end' })
        : room > 84 && note(f, outbound ? spot : [s.second, s.from], [-shift, outbound ? 10 : 50 * side], words, { tone: 'short', at: 'end' }),
    ]
  }
  const delay = (f, s, side) => {
    const { lands, early, late } = times(s)
    const words = `${lasts(settle(late))} late`, wide = G.width(words, 15, 700)
    return [
      late * f.px > 18 && line(f, [stop, foundry], [lands - 18 / f.px, foundry], { tone: 'short', size: 6 }),
      s.ours && !early && pilot(f.at(...until(pilotPath(s), stop).at(-1))),
      f.upright ? note(f, [lands, foundry], [24 * side, Math.max(0, 22 - late * f.px)], words, { tone: 'short', at: side > 0 ? 'start' : 'end' })
        : note(f, [stop, foundry], [G.clamp(late * f.px - wide / 2, 12, (f.end - stop) * f.px - wide), 34 * side], words, { tone: 'short' }),
    ]
  }
  const cutoff = (f, s, side) => {
    const along = t => [deadline + trip * t, G.mix(s.from, foundry, t)]
    const roomy = !f.upright && (deadline - (s.ours ? s.first : 0)) * f.px > 210
    return [
      line(f, along(0.05), along(0.95), { tone: 'soft', size: 2.5, dash: '0 7', cap: 'round' }),
      roomy ? note(f, [stop, foundry], [-50, -34 * side], `must leave by ${clock(deadline)}`, { size: 14, weight: 600, tone: 'soft', at: 'end' }) : hour(f, deadline, true),
    ]
  }
  const crews = (f, s) => {
    const far = f.upright ? 125 : 60, near = f.upright ? 148 : 125
    return [
      !(times(s).early && s.second < s.first + trip) && note(f, [s.first + near, near], [-28, 0], 'our pilot', { at: 'end' }),
      !s.ours && note(f, [s.second + far, seller - far], [16, 0], ['the seller’s ship', 'their ship'], { room: f.upright ? 80 : (stop - s.second - far) * f.px - 24 }),
    ]
  }

  const limits = now => now.from === quarry
    ? { first: [0, Math.min(deadline, now.second - apart)], second: [now.first + apart, latest] }
    : { first: [0, deadline], second: [0, latest] }
  const leave = (now, which, t) => ({ [which]: G.clamp(t, ...limits(now)[which]) })
  const handle = (f, s, which, lane, label) =>
    G.knob(...f.at(s[which], lane), { r: 17, way: f.way, grab: `leave:${which}`, label, now: s[which] / 60, low: 0, high: latest / 60 })

  const story = s => {
    const { back, early, late } = times(s)
    const last = clock(deadline), is = s.from ? 'gets there' : 'is back'
    if (!s.ours) return late
      ? `The seller’s ship needs no pilot of ours, but it lands ${lasts(late)} late. It has to leave by ${last}.`
      : `The seller brings the second batch on its own ship, so our pilot flies once. It costs ${cr(price)}, and Foundry takes in ${cr(receipts)}.`
    if (early && late) return `To land by ${clock(stop)} the second trip must leave by ${last}. The pilot ${is} at ${clock(back)}, so no departure works.`
    if (early) return s.from
      ? `The ore is bought, but our only pilot has to fetch it. At ${clock(s.second)} the pilot is still on the way.`
      : `The forecast counts two batches by ${clock(stop)}. At ${clock(s.second)}, when the second one leaves, the only pilot is still on the first trip.`
    return s.from
      ? `Buying does not help if the same pilot has to fetch it. Out, across and back takes ${lasts(3 * trip)}, and Foundry stops after ${stop / 60}.`
      : `Out, back and out again takes ${lasts(3 * trip)}. Foundry stops after ${stop / 60}, so the second batch lands ${lasts(late)} late and counts for nothing.`
  }

  G.figure('timetable', {
    claim: 'One pilot cannot fly two trips at once',
    rule: ['501', '503', '505'],
    layout: 'split',
    state: { first: 0, second: 240, from: quarry, ours: true },
    draw(s, v) {
      const f = frame(v), { early, late, lands } = times(s)
      const own = v.now.from === quarry, side = own ? 1 : -1
      return {
        h: f.h,
        body: [
          G.group([
            hours(f), places(f), lanes(f, s, own), wall(f, s, side), late > 0 && cutoff(f, s, side), flights(f, s), crews(f, s),
            batch(f.at(lands, foundry), !early && !late), batch(f.at(s.first + trip, foundry), true),
            early > 0 && clash(f, s, side), late > 0 && delay(f, s, side),
          ]),
          handle(f, s, 'first', quarry, 'First trip leaves at this hour'), handle(f, s, 'second', s.from, 'Second trip leaves at this hour'),
        ],
      }
    },
    grab: { leave: (now, p, which, v) => leave(now, which, frame(v).read(p)) },
    nudge: { leave: (now, { dx, dy }, which, v) => leave(now, which, now[which] + (frame(v).upright ? dx - dy : dx + dy) * tick) },
    say: story,
    sign: s => works(s)
      ? { state: 'holds', word: 'Self-maintaining', figure: '2 of 2', note: `Both there by ${clock(stop)}, and ${cr(judge(s).margin)} is left.` }
      : { state: 'short', word: 'Physically short', figure: '1 of 2', note: `One batch short at Foundry, ${clock(stop)}.` },
    tries: [
      { name: 'The forecast', set: { first: 0, second: 240, from: quarry, ours: true } },
      { name: 'Wait for the pilot', set: { first: 0, second: 360, from: quarry, ours: true } },
      { name: 'Buy it, then fetch it', set: { first: 0, second: 360, from: seller, ours: true } },
      { name: 'Buy it delivered', set: { first: 0, second: 240, from: seller, ours: false } },
    ],
    table: s => {
      const { back, lands, early, late } = times(s)
      return {
        head: ['', 'Leaves', 'Lands', 'Flown by', `There by ${clock(stop)}`],
        rows: [
          ['First batch', clock(s.first), clock(s.first + trip), 'our pilot', 'yes'],
          ['Second batch', clock(s.second), clock(lands), !s.ours ? 'the seller' : early ? `nobody, our pilot is free at ${clock(back)}` : 'our pilot', early || late ? 'no' : 'yes'],
        ],
      }
    },
  })
}
