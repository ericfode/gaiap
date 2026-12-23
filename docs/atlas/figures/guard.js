{
  const { G } = globalThis
  const { h, cr, num, clamp, range, sum, word, lantern: L } = G
  const { guard, exchange, freight, outer } = Object.fromEntries(L.jobs.map(job => [job.id, job]))
  const flown = L.jobs.filter(job => job.trips && job !== guard).toSorted((a, b) => b.trips - a.trips)
  const shown = [exchange, freight, outer], others = flown.filter(job => !shown.includes(job))
  const groups = [...shown, { id: 'others', name: `${G.capital(word(others.length))} other jobs`, trips: sum(others, job => job.trips), lost: others.flatMap(job => job.lost) }]
  const kept = sum(Object.values(L.escort.now)), all = sum(flown, job => job.trips), alone = flown.flatMap(job => job.lost)

  L.guard = { escort: { exchange: Math.min(kept, exchange.trips) }, grown: exchange.trips / exchange.ships * L.room.find(spot => spot.job === exchange.id).ships + exchange.trips }

  const ship = exchange.lost[0].value, needed = Math.ceil(guard.wrecks / ship), risk = sum(alone, loss => loss.value)
  const ease = t => t * t * (3 - 2 * t)
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const blend = (a, b, t) => a.map((x, i) => lerp(x, b[i], t))
  const whole = money => num(money / 100)

  const phone = w => {
    const across = 40, cell = w / across
    let y = 104
    const fields = groups.map(job => {
      const top = y + 24
      y = top + Math.ceil(job.trips / across) * cell + 12
      return { job, x: 0, y: top, seat: i => [i % across * cell + cell / 2, top + Math.floor(i / across) * cell + cell / 2] }
    })
    return { tall: true, w, cell, fields, h: y, k: w / risk }
  }
  const desk = w => {
    const top = 172, high = 196, gap = 40, cells = down => sum(groups, job => Math.ceil(job.trips / down))
    let cell = 20
    while (cells(Math.floor(high / cell)) * cell + gap * (groups.length - 1) > w) cell -= 0.1
    const down = Math.floor(high / cell)
    let x = 0
    const fields = groups.map(job => {
      const from = x
      x += Math.ceil(job.trips / down) * cell + gap
      return { job, x: from, y: top, room: job.id === 'others' ? w - from : x - from - 10, seat: i => [from + Math.floor(i / down) * cell + cell / 2, top + i % down * cell + cell / 2] }
    })
    return { tall: false, w, cell, fields, h: top + down * cell + 4, k: Math.min(w, 940) / risk }
  }
  const plan = v => v.w < 640 ? phone(v.w) : desk(v.w)

  const lostAt = job => job.lost.map((_, i) => Math.floor(job.trips * (0.86 - i * 0.4)))
  const seats = (p, share) => p.fields.flatMap(({ job, seat }) => range(share[job.id] ?? 0).map(seat))
  const wander = i => i * 0.618 % 1
  const flight = (t, i) => ease(clamp(t * 1.5 - wander(i) * 0.5, 0, 1))
  const staying = (job, open) => job === outer ? open : 1
  const tally = job => job.lost.length ? `${word(job.lost.length)} lost, ${whole(sum(job.lost, loss => loss.value))}` : 'none lost'

  const wrecks = (p, { job, seat }, open) => staying(job, open) > 0 && G.group(lostAt(job).map(i => {
    const [x, y] = seat(i), r = p.tall ? 12 : 17
    return [G.dot(x, y, r * 0.86, { fill: 'ground' }), G.icon('burst', x, y, r * 2, { tone: 'short' })]
  }), { fade: staying(job, open), k: `wrecks-${job.id}` })

  const toggle = (p, [x, y], open) => [
    G.box(x - 2, y - 4, 96, 28, { fill: 'transparent' }),
    G.box(x + 1, y + 1, 32, 18, { r: 9, fill: open > 0.5 ? 'ink' : 'ground', line: 'ink' }),
    G.dot(x + lerp(10, 24, open), y + 10, 5, { fill: open > 0.5 ? 'ground' : 'ink' }),
    G.text(x + 41, y + 10, 'Keep it', { weight: 700, mid: true }),
  ]

  const dots = (p, { job, seat }, open) => {
    const lost = lostAt(job), d = range(job.trips).filter(i => !lost.includes(i)).map(i => {
      const [x, y] = seat(i)
      return `M${(x - 0.01).toFixed(1)} ${y.toFixed(1)}h.01`
    }).join('')
    return G.shape(d, { line: 'soft', size: p.cell * 0.38, fade: lerp(0.2, 0.7, staying(job, open)), k: `dots-${job.id}` })
  }

  const label = (p, { job, x, y, room }, open, chosen) => {
    const closed = staying(job, open) < 0.5, said = closed ? 'closed' : tally(job), tone = closed ? 'soft' : job.lost.length ? 'short' : 'ink'
    const trips = G.count(job.trips, 'trip'), choice = job === outer && chosen > 0 && G.group(toggle(p, p.tall ? [78, y - 23] : [x, y - 22], open), { fade: chosen, tap: 'keep', on: open > 0.5, label: 'Keep it: Outer run', k: 'keep' })
    return p.tall ? [
      G.text(0, y - 8, job.name, { size: 16, weight: 800, halo: true }),
      G.text(p.w, y - 8, [`${trips}, ${said}`, `${trips}, ${said.split(',')[0]}`], { room: choice ? p.w - 180 : p.w - 90, weight: 600, at: 'end', tone, halo: true }),
      choice,
    ] : [
      G.text(x, y - 46, job.name, { size: 18, weight: 800 }),
      G.text(x, y - 27, trips),
      choice || G.text(x, y - 9, [said, said.split(',')[0]], { weight: 700, tone, room }),
    ]
  }

  const scales = (p, s, open) => {
    const far = part(s.step, 1.5, 2) * (1 - part(s.keep, 0, 0.5)), high = 22, k = p.k, left = risk - (1 - open) * sum(outer.lost, loss => loss.value)
    let x = 0
    const piece = (value, name) => {
      const wide = value * k, from = x
      x += wide
      return wide > 3 && [G.box(from, 24, wide - 2, high, { fill: 'short' }), G.text(from + wide / 2 - 1, 24 + high / 2, name, { size: 14, weight: 700, at: 'middle', mid: true, tone: 'ground', room: wide - 12 })]
    }
    const missing = (needed - 1) * ship * k, end = needed * ship * k
    return [
      G.text(0, 15, `${open > 0.5 ? 'Lost flying alone' : 'Left to save'}, ${whole(left)}`, { size: 16, weight: 700 }),
      piece(ship, exchange.name), outer.lost.map(loss => piece(loss.value * open, outer.name)),
      far > 0 && G.group([
        G.box(end - missing + 1, 25, missing - 4, high - 2, { fill: 'none', line: 'short', dash: '5 4' }),
        G.text(end + 10, 24 + high / 2, ['A second ship would pay for Guard', 'A second pays for Guard'], { mid: true, room: p.w - end - 10 }),
      ], { fade: far, k: 'second' }),
      G.text(0, 67, `Guard lost, ${whole(guard.wrecks)}`, { size: 16, weight: 700 }),
      G.box(0, 74, guard.wrecks * k - 2, high, { fill: 'ink' }),
    ]
  }

  const covered = `${word(Math.round(kept / exchange.trips * 3))} of three`
  const scene = s => s.step >= 2 && s.keep ? 3 : Math.floor(s.step)
  const scenes = [
    {
      say: `A dot is a trip, a shield an escort. ${G.capital(word(alone.length))} ships were lost, all flying alone, ${word(outer.lost.length)} of them on Outer run.`,
      sign: { state: 'short', word: 'Cost', figure: cr(-guard.wrecks), note: `One ship of its own. ${num(kept)} of ${num(all)} trips had an escort.` },
    },
    {
      say: `Outer run closes and takes ${word(outer.lost.length)} of the ${word(alone.length)} losses with it. ${G.capital(word(exchange.lost.length))} ${exchange.name} ship is left to save.`,
      sign: { state: 'unknown', word: 'One ship left', figure: cr(ship), note: `Guard itself lost ${cr(guard.wrecks)} this week.` },
    },
    {
      say: `Guard pays only if it saves ${word(needed)} ${exchange.name} ships a week. Its ${num(kept)} escorts cover ${covered} trips there, and half once ${L.room[0].ships} more ships fly.`,
      sign: { state: 'unknown', word: 'Try Exchange', figure: G.count(L.guard.escort.exchange, 'trip'), note: 'Fly there next week, then count again.' },
    },
    {
      say: `Projected: escorts cover all ${num(outer.trips)} trips of Outer run, and ${L.escort.next.exchange} on Exchange. Outer run would still lose money.`,
      sign: { state: 'unknown', word: 'Try Outer run', figure: G.count(L.escort.next.outer, 'trip'), note: 'One ship saved there pays for a week of Guard.' },
    },
  ]

  G.figure('job-guard', {
    claim: `Guard cost ${cr(guard.wrecks)}, and only ${whole(ship)} is left to save`,
    rule: ['707', '1006', '309'],
    state: { step: 0, keep: 0 },
    rest: { step: 2 },
    enter: () => G.walk(0, 2, 2300),
    pick: {
      step: (now, step) => ({ set: { step, keep: 0 }, ms: 1700 * Math.max(1, Math.abs(step - now.step)), ease: t => t }),
    },
    tap: { keep: now => ({ set: { step: 2, keep: 1 - now.keep }, ms: 1700, ease: t => t }) },
    draw(s, v) {
      const p = plan(v), open = 1 - ease(part(s.step, 0.1, 0.9)) * (1 - ease(part(s.keep, 0, 0.5)))
      const from = seats(p, L.escort.now), alike = seats(p, L.guard.escort), split = seats(p, L.escort.next), size = p.cell * 1.02
      return { h: p.h, body: [
        scales(p, s, open),
        p.fields.map(one => dots(p, one, open)),
        h`<g data-k="escort" opacity="${lerp(1, 0.55, part(s.step, 1.5, 2))}">${from.map((seat, i) => {
          const t = flight(part(s.step, 1, 2), i), u = flight(s.keep, i), [x, y] = blend(seat, blend(alike[i], split[i], u), t)
          return G.icon('shield', x, y, size, { tone: s.step > 1.5 ? 'build' : 'ink' })
        })}</g>`,
        p.fields.map(one => wrecks(p, one, open)),
        p.fields.map(one => label(p, one, open, part(s.step, 0.5, 0.9))),
      ] }
    },
    controls: { kind: 'steps', key: 'step', label: 'Where the escort flies', names: ['This week', 'Close Outer run', 'Move the escort'] },
    say: s => scenes[scene(s)].say,
    sign: s => scenes[scene(s)].sign,
    table: () => ({
      head: ['Job', 'Trips', 'Escorted', 'Lost alone', 'Lost with an escort', 'Price of the lost ships', 'Result', 'Escorted next week', 'Escorted if Outer run stays'],
      rows: [
        ...flown.map(job => [job.name, num(job.trips), num(L.escort.now[job.id] ?? 0), num(job.lost.length), '0', cr(job.wrecks), cr(job.net), num(L.guard.escort[job.id] ?? 0), num(L.escort.next[job.id] ?? 0)]),
        ['Guard itself', num(guard.trips), '', num(guard.lost.length), '', cr(guard.wrecks), cr(guard.net), '', ''],
        [`${outer.name}, had no ship been lost`, num(outer.trips), '', '', '', '', cr(outer.net + outer.wrecks), '', ''],
        [`Exchange with ${L.guard.grown / exchange.trips * exchange.ships - exchange.ships} more ships`, num(L.guard.grown), '', '', '', '', '', num(kept), ''],
      ],
    }),
  })
}
