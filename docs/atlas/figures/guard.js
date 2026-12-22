{
  const { G } = globalThis
  const { h, cr, num, clamp, range, sum, lantern: L } = G
  const guard = L.jobs.find(job => job.id === 'guard')
  const flown = L.jobs.filter(job => job.trips && job !== guard).toSorted((a, b) => b.trips - a.trips)
  const all = sum(flown, job => job.trips), kept = sum(Object.values(L.escort.now)), ships = sum(flown, job => job.lost.length)
  const ease = t => t * t * (3 - 2 * t)
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)

  const tally = job => job.lost.length ? `${G.word(job.lost.length)} lost` : 'none lost'

  const plan = v => {
    if (v.w < 640) {
      const cell = 9.2, across = Math.floor(v.w / cell), head = 30, gap = 12
      let y = 0
      const fields = flown.map(job => {
        const top = y + head, high = Math.ceil(job.trips / across) * cell
        y = top + high + gap
        return { job, x: 0, y: top, seat: i => [i % across * cell + cell / 2, top + Math.floor(i / across) * cell + cell / 2] }
      })
      return { tall: true, w: v.w, cell, fields, h: y }
    }
    const gap = v.wide ? 34 : 22, top = 74, high = v.wide ? 330 : 280
    const least = job => Math.max(G.width(job.name, 18, 800), G.width(G.count(job.trips, 'trip'), 15, 500), G.width(tally(job), 15, 700))
    const across = (job, cell) => Math.max(least(job), Math.ceil(job.trips / Math.floor(high / cell)) * cell)
    const need = cell => sum(flown, job => across(job, cell)) + gap * (flown.length - 1)
    let cell = 24
    while (need(cell) > v.w) cell -= 0.1
    const down = Math.floor(high / cell)
    let x = 0
    const fields = flown.map(job => {
      const from = x
      x += across(job, cell) + gap
      return { job, x: from, y: top, seat: i => [from + Math.floor(i / down) * cell + cell / 2, top + i % down * cell + cell / 2] }
    })
    return { tall: false, w: v.w, cell, fields, h: top + down * cell + 6 }
  }

  const lostAt = job => job.lost.map((_, i) => Math.floor(job.trips * (0.86 - i * 0.3)))
  const seats = (p, share) => p.fields.flatMap(({ job, seat }) => range(share[job.id] ?? 0).map(seat))
  const wander = i => i * 0.618 % 1

  const wrecks = (p, { job, seat }) => lostAt(job).map(i => {
    const [x, y] = seat(i), r = p.tall ? 13 : 19
    return [G.dot(x, y, r * 0.86, { fill: 'ground' }), G.icon('burst', x, y, r * 2, { tone: 'short' })]
  })

  const field = (p, { job, x, y, seat }) => {
    const lost = lostAt(job), names = tally(job)
    const dots = range(job.trips).filter(i => !lost.includes(i)).map(i => {
      const [cx, cy] = seat(i)
      return `M${(cx - 0.01).toFixed(1)} ${cy.toFixed(1)}h.01`
    }).join('')
    const size = p.tall ? 16 : 18
    return [
      G.shape(dots, { line: 'soft', size: p.cell * 0.38, fade: 0.7 }),
      p.tall ? [
        G.text(0, y - 10, job.name, { size, weight: 700 }),
        G.text(p.w, y - 10, `${G.count(job.trips, 'trip')}, ${names}`, { size: 14, weight: 600, at: 'end', tone: lost.length ? 'short' : 'ink' }),
      ] : [
        G.text(x, y - 48, job.name, { size, weight: 800 }),
        G.text(x, y - 28, G.count(job.trips, 'trip'), { size: 15 }),
        G.text(x, y - 10, names, { size: 15, weight: 700, tone: lost.length ? 'short' : 'ink' }),
      ],
    ]
  }

  G.figure('job-guard', {
    claim: 'The escort was not where the ships were lost',
    rule: ['400', '1007'],
    state: { step: 0 },
    rest: { step: 1 },
    enter: () => G.walk(0, 1, 1900),
    pick: { step: (now, value) => ({ set: { step: value }, ms: 1900, ease: t => t }) },
    draw(s, v) {
      const p = plan(v), from = seats(p, L.escort.now), to = seats(p, L.escort.next), size = p.cell * 1.02
      return { h: p.h, body: [
        p.fields.map(one => field(p, one)),
        h`<g data-k="escort">${from.map(([x, y], i) => {
          const [a, b] = to[i], t = ease(part(s.step * 1.5 - wander(i) * 0.5, 0, 1)), arc = Math.sin(t * Math.PI) * (p.tall ? 14 : 46)
          return G.icon('shield', lerp(x, a, t), lerp(y, b, t) - arc, size, { tone: s.step > 0.5 ? 'build' : 'ink' })
        })}</g>`,
        p.fields.map(one => wrecks(p, one)),
      ] }
    },
    controls: { kind: 'steps', key: 'step', label: 'Where the escort flies', names: ['This week', 'Move the escort'] },
    say: s => s.step
      ? `The same ${kept} escorts cover every Outer run trip, and ${L.escort.next.exchange} on Exchange. This is a plan, not a promise.`
      : `One dot is one trip, a shield is an escort. ${G.capital(G.word(ships))} ships were lost, all of them flying alone, two on Outer run.`,
    sign: s => s.step
      ? { state: 'unknown', word: 'Worth a try', figure: cr(guard.wrecks), note: 'One saved Outer run ship pays for a week of Guard.' }
      : { state: 'short', word: 'Cost', figure: cr(-guard.wrecks), note: `One ship of its own. ${num(kept)} of ${num(all)} trips had an escort.` },
    table: () => ({
      head: ['Job', 'Trips', 'Escorted', 'Lost alone', 'Lost with an escort', 'Escorted if moved'],
      rows: flown.map(job => [job.name, num(job.trips), num(L.escort.now[job.id] ?? 0), num(job.lost.length), '0', num(L.escort.next[job.id] ?? 0)]),
    }),
  })
}
