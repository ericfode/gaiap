{
  const { G } = globalThis
  const { h, cr, num, clamp, sum } = G

  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const whole = value => cr(G.snap(value, 100), { sign: true })
  const bare = value => cr(G.snap(Math.abs(value), 100))
  const money = value => num(value / 100, { sign: true })
  const toneOf = value => value < 0 ? 'short' : 'trade'
  const height = (bar, s) => lerp(s.week.mean, bar.each, s.split)
  const result = bar => `${bar.lost === null ? 'at most ' : ''}${money(bar.value)}`

  const missing = { name: 'Unexplained' }
  const listed = week => [...Object.values(week.bars), ...week.gap ? [{ ...missing, value: week.gap, each: week.gap / week.spare, units: week.spare, start: week.units, at: Object.keys(week.bars).length }] : []]

  const upright = (s, v) => {
    const { week, split } = s, bars = listed(week), size = 16, line = 20
    const gaps = Math.max(1, bars.length - 1), space = Math.min(18, v.w * 0.16 / gaps) * split
    const unit = (v.w - (bars.length - 1) * space) / (week.units + (week.gap ? week.spare : 0)), scale = 220 / (week.up + week.down || 1)
    const shapes = bars.map(bar => {
      const each = bar.name === missing.name ? bar.each : height(bar, s), long = Math.max(Math.abs(each) * scale, 2)
      return { bar, each, x: bar.start * unit + bar.at * space, wide: Math.max(bar.units * unit, 2), top: each >= 0 ? -long : 0, long }
    })
    const place = (one, side, placed) => {
      const { bar } = one, lost = bar.name === missing.name, right = side < 0 || lost
      const lines = [bar.name, lost ? money(bar.value) : result(bar), ...lost || bar.ships ? [] : [bar.ships === 0 ? 'no ships' : 'ships?']]
      const wide = Math.max(...lines.map((text, i) => G.width(text, size, i ? 600 : 800))), high = lines.length * line
      const x = clamp(right ? one.x + one.wide - wide : one.x, 0, Math.max(0, v.w - wide))
      const over = two => two.x < x + wide + 10 && two.x + two.wide > x - 10, long = Math.max(0, one.each * side) && one.long
      const hit = away => placed.find(two => over(two) && away < two.away + two.high + 8 && away + high > two.away - 8)
      let away = Math.max(0, ...shapes.filter(two => over(two) && two.each * side > 0).map(two => two.long)) + 11
      for (let two = hit(away); two; two = hit(away)) away = two.away + two.high + 10
      return { bar, lines, high, wide, away, side, x, right, long, edge: right ? one.x + one.wide - 1 : one.x + 1 }
    }
    const lift = (list, side) => list.reduce((placed, one) => [...placed, place(one, side, placed)], [])
    const own = shapes.filter(one => one.bar.name !== missing.name), gone = shapes.find(one => one.bar.name === missing.name)
    const up = lift(own.filter(one => one.each >= 0).toReversed(), 1), down = lift(own.filter(one => one.each < 0), -1)
    if (gone) [[up, 1], [down, -1]].map(([list, side]) => [list, place(gone, side, list)]).toSorted(([, a], [, b]) => a.away - b.away).slice(0, 1).forEach(([list, one]) => list.push(one))
    const deep = list => Math.max(0, ...list.map(one => one.away + one.high))
    const zero = 96 + Math.max(week.up * scale + 4, deep(up))
    return { size, line, shapes, placed: [...up, ...down], zero, scale, h: zero + Math.max(week.down * scale + 4, deep(down)) + 8 }
  }

  const comb = (bar, x, y, wide, high, way) => {
    const ships = Math.round(bar.ships ?? 0), along = way === 'h' ? wide : high, unit = along / ships
    if (!(ships > 1) || unit < 2.4) return `M${x.toFixed(1)} ${y.toFixed(1)}h${wide.toFixed(1)}v${high.toFixed(1)}h${(-wide).toFixed(1)}z`
    const own = unit - Math.min(1.4, unit * 0.22)
    return G.range(ships).map(i => way === 'h'
      ? `M${(x + i * unit).toFixed(2)} ${y.toFixed(1)}h${own.toFixed(2)}v${high.toFixed(1)}h${(-own).toFixed(2)}z`
      : `M${x.toFixed(1)} ${(y + i * unit).toFixed(2)}h${wide.toFixed(1)}v${own.toFixed(2)}h${(-wide).toFixed(1)}z`).join('')
  }
  const hollow = (x, y, wide, high) => G.box(x + 1, y + 1, wide - 2, high - 2, { fill: 'none', line: 'ink', size: 2, dash: '5 4' })
  const solid = (one, ...place) => one.bar.name === missing.name ? hollow(...place.slice(0, 4)) : G.shape(comb(one.bar, ...place), { fill: toneOf(one.each) })

  const standing = (s, v) => {
    const p = upright(s, v), seen = part(s.split, 0.6, 1), dim = one => s.look && s.look !== one.bar.name ? 0.35 : 1
    return {
      h: p.h,
      body: [
        measure(s, v, p),
        p.shapes.map(one => G.group(solid(one, one.x, p.zero + one.top, one.wide, one.long, 'h'), { fade: one.bar.name === missing.name ? seen : dim(one), k: `bar-${one.bar.name}` })),
        G.rule(0, p.zero, v.w, p.zero, { tone: 'ink', size: 2 }),
        p.placed.map(one => {
          const last = one.side > 0 ? p.zero - one.away : p.zero + one.away + one.high - 5
          return G.group([
            one.away > one.long + 20 && G.rule(one.edge, p.zero - one.side * (one.long + 3), one.edge, p.zero - one.side * (one.away - 5), { tone: 'ink', size: 1.5 }),
            one.lines.map((text, i) => G.text(one.right ? one.x + one.wide : one.x, last - (one.lines.length - 1 - i) * p.line, text, { size: p.size, weight: i ? 600 : 800, at: one.right ? 'end' : 'start', tone: i === 1 && one.bar.value < 0 && one.bar.name !== missing.name ? 'short' : i === 2 ? 'soft' : 'ink' })),
          ], { fade: seen * dim(one), k: `name-${one.bar.name}` })
        }),
        s.split === 1 && p.placed.filter(one => one.bar.name !== missing.name).map(one => {
          const shape = p.shapes.find(two => two.bar === one.bar), left = Math.min(shape.x, one.x) - 3, right = Math.max(shape.x + shape.wide, one.x + one.wide) + 3, reach = one.away + one.high
          return G.box(left, one.side > 0 ? p.zero - reach : p.zero, right - left, reach, { fill: 'transparent', tap: `look:${one.bar.name}`, on: s.look === one.bar.name, label: `${one.bar.name}, ${result(one.bar)}` })
        }),
      ],
    }
  }

  const rounds = [1, 2, 5].flatMap(first => G.range(9, 2).map(power => first * 10 ** power)).toSorted((a, b) => a - b)
  const measure = (s, v, p) => {
    const mark = rounds.find(each => each * p.scale > 46)
    if (!mark || mark > s.week.up * 1.02 || s.week.flat) return null
    const y = p.zero - mark * p.scale, words = `${num(mark / 100)} cr a ship`, wide = G.width(words, 14)
    const beside = one => one.x + one.wide > v.w - wide - 8, free = !p.placed.some(one => one.side > 0 && beside(one) && p.zero - one.away > y - 26 && p.zero - one.away - one.high < y + 4) && !p.shapes.some(one => beside(one) && p.zero + one.top < y + 4)
    return G.group([G.rule(0, y, v.w, y, { tone: 'rule', size: 1 }), free && G.text(v.w, y - 7, words, { size: 14, tone: 'soft', at: 'end' })], { fade: part(s.split, 0.6, 1), k: 'measure' })
  }

  const lying = (s, v) => {
    const { week, split } = s, bars = listed(week), size = 16, thick = 210 / (week.units + (week.gap ? week.spare : 0) || 1)
    const wide = bar => Math.max(G.width(bar.name, size, 800), G.width(bar.name === missing.name ? money(bar.value) : result(bar), size, 600)) + 10
    const most = bars.filter(bar => bar.each >= 0), least = bars.filter(bar => bar.each < 0), cut = v.w * 0.46
    const room = scale => Math.max(week.down * scale, ...most.map(bar => Math.min(cut, wide(bar)))) + Math.max(week.up * scale, ...least.map(bar => Math.min(cut, wide(bar))))
    let low = 0, high = v.w / (week.up + week.down || 1)
    for (const _ of G.range(24)) room((low + high) / 2) <= v.w ? low = (low + high) / 2 : high = (low + high) / 2
    const scale = low, zero = Math.max(week.down * scale, ...most.map(bar => Math.min(cut, wide(bar))))
    let y = 100
    const rows = bars.map(bar => {
      const lost = bar.name === missing.name, each = lost ? bar.each : height(bar, s), long = Math.max(Math.abs(each) * scale, 2), tall = Math.max(bar.units * thick, 3), row = Math.max(tall, lerp(tall, 42, split)) + 10 * split
      const at = { bar, lost, each, long, tall, y: y + (row - 10 * split - tall) / 2, mid: y + (row - 10 * split) / 2, row }
      y += row
      return at
    })
    return { zero, rows, h: y + 6, cut, size }
  }

  const list = (s, v) => {
    const p = lying(s, v), seen = part(s.split, 0.6, 1), dim = one => s.look && s.look !== one.bar.name ? 0.35 : 1
    return {
      h: p.h,
      body: [
        p.rows.map(one => {
          const place = [one.each < 0 ? p.zero - one.long : p.zero, one.y, one.long, one.tall]
          return G.group(solid(one, ...place, 'v'), { fade: one.lost ? seen : dim(one), k: `bar-${one.bar.name}` })
        }),
        G.rule(p.zero, 92, p.zero, p.h, { tone: 'ink', size: 2 }),
        p.rows.map(one => {
          const right = one.bar.each < 0, x = right ? p.zero + 9 : p.zero - 9, at = right ? 'start' : 'end', value = one.lost ? money(one.bar.value) : result(one.bar)
          return G.group([
            G.text(x, one.mid - 3, shorter(one.bar.name), { size: p.size, weight: 800, at, room: right ? v.w - x : x }),
            G.text(x, one.mid + 15, [value, value.replace('at most ', '\u2264')], { size: 15, weight: 600, at, room: right ? v.w - x : x, tone: right && !one.lost ? 'short' : 'ink' }),
          ], { fade: seen * dim(one), k: `name-${one.bar.name}` })
        }),
        s.split === 1 && p.rows.filter(one => !one.lost).map(one => G.box(0, one.mid - Math.max(one.tall, 44) / 2, v.w, Math.max(one.tall, 44), { fill: 'transparent', tap: `look:${one.bar.name}`, on: s.look === one.bar.name, label: `${one.bar.name}, ${result(one.bar)}` })),
      ],
    }
  }
  const shorter = name => [name, ...G.range(Math.max(0, name.length - 4)).map(i => `${name.slice(0, name.length - 2 - i).trim()}\u2026`)]

  const total = (s, v) => {
    const { week } = s, sure = week.flat ? week.says : week.told ? week.says ?? week.earned : null
    const size = v.w < 480 ? 40 : 46
    return G.group([
      sure === null ? G.text(0, size * 0.84, 'No total yet', { size: size * 0.7, weight: 800, tone: 'soft' }) : G.text(0, size * 0.84, `${money(sure)}\u00a0cr`, { size, weight: 800 }),
      G.text(0, size * 0.84 + 26, `${week.example ? 'Example week' : 'Your week'}${week.ships ? `, ${G.count(Math.round(week.ships), 'ship')}` : ''}`, { size: 16, weight: 600 }),
    ], { k: 'total' })
  }
  const block = (s, v) => {
    const long = 120, y = s.week.mean < 0 ? 96 : 96 + long
    return { h: 96 + long + 8, body: [G.shape(comb(s.week, 0, 96, v.w, long, 'h'), { fill: toneOf(s.week.mean), k: 'block' }), G.rule(0, y, v.w, y, { tone: 'ink', size: 2 })] }
  }
  const empty = v => ({ h: 200, body: [G.rule(0, 160, v.w, 160, { tone: 'ink', size: 2 }), G.text(v.w / 2, 120, 'Your jobs will stand here', { size: 18, weight: 700, at: 'middle', tone: 'soft' })] })

  const few = names => names.length > 3 ? `${names.slice(0, 2).join(', ')} and ${names.length - 2} more` : G.list(names)
  const story = bar => {
    const spent = `${bare(bar.out)} went out, ${bare(bar.back)} came back`
    return `${spent}${bar.lost ? `, ships worth ${bare(bar.lost)} were lost` : ''}${bar.kept ? `, goods for ${bare(bar.kept)} ${bar.kept < 0 ? 'left the shelf' : 'stayed on the shelf'}` : ''}.`
  }
  const looked = bar => ({
    sign: { state: bar.value < 0 ? 'short' : 'funded', word: bar.name, figure: whole(bar.value), note: bar.ships ? `${G.count(bar.ships, 'ship')}, ${whole(bar.each)} each.` : bar.ships === 0 ? 'No ships of its own.' : 'Write its ships to see what one brings.' },
    say: story(bar),
  })
  const outlook = week => {
    const bars = Object.values(week.bars), worst = bars.find(bar => bar.name === week.first?.name), best = bars.find(bar => bar.ships)
    if (week.wrong) return { sign: { state: 'unknown', word: 'Check one cell', note: week.wrong }, say: 'The picture waits for it.' }
    if (week.flat) return { sign: { state: 'unknown', word: 'Which job earned it?', figure: whole(week.says) }, say: 'One number for the whole faction cannot tell. Write what each job spent and what came back.' }
    if (!bars.length) return { sign: { state: 'unknown', word: 'Start with one job', note: 'Its ships, what it spent and what came back.' }, say: 'Add the wallet before and after, and you see whether your list is complete.' }
    if (!week.told) return { sign: { state: 'unknown', word: `Fill in ${few(week.blank)}`, note: 'Went out or Came back is still empty.' }, say: 'Without it there is no total, and nobody knows which job to look at first.' }
    if (week.unsure.length) return { sign: { state: 'unknown', word: 'Did a ship get lost?', note: `Write what it had cost, or 0, for ${few(week.unsure)}.` }, say: 'One lost ship can turn the best job into the worst.' }
    const missed = week.known ? week.gap ? `${bare(week.gap)} ${week.gap < 0 ? 'is missing' : 'arrived that no job explains'}` : 'Wallet and jobs agree' : null
    if (week.first.look === 'gap') return { sign: { state: 'short', word: 'Find this first', figure: bare(week.gap), note: 'The wallet and the jobs do not agree.', open: ['trust', 'How to find it'] }, say: `${week.first.loss ? `The worst job lost only ${bare(week.first.loss)}` : 'No job lost money'}, but ${missed}. That can change which job is best.` }
    if (worst.value < 0) {
      const alone = worst.lost && worst.value + worst.lost > 0 ? `Without its lost ships it would show ${whole(worst.value + worst.lost)}. ` : ''
      return { sign: { state: 'short', word: worst.name, figure: whole(worst.value), note: 'Look here first.', open: ['job-ice', 'Does it feed another job?'] }, say: `${alone}${missed ? `${missed}${week.gap ? week.first.steady ? ', too little to change that' : '. That could change which job is worst' : ''}.` : 'Add the wallet before and after to see whether something is missing.'}` }
    }
    return { sign: { state: 'holds', word: 'No job lost money', figure: whole(week.earned), note: `${worst.name} brought least.`, open: ['ship', 'Would its ships earn more elsewhere?'] }, say: `${best ? `A ship on ${best.name} brought ${whole(best.each)}. ` : 'Write the ships of each job to see what one ship brings. '}${missed ? `${missed}.` : 'Add the wallet before and after to see whether something is missing.'}` }
  }
  const told = s => s.week.bars[s.look] ? looked(s.week.bars[s.look]) : outlook(s.week)

  G.figure('own', {
    claim: 'Your own week, job by job',
    rule: ['1004', '203', '502', '801'],
    layout: 'own',
    state: { split: 1, look: '', week: G.ledger.reckon({ jobs: [] }) },
    enter: () => [{ set: { split: 0 }, ms: 700 }, { set: { split: 1 }, ms: 1500 }],
    tap: { look: (now, name) => ({ set: { look: now.look === name ? '' : name }, ms: 200 }) },
    draw(s, v) {
      const count = Object.keys(s.week.bars).length
      const { h: high, body } = s.week.flat ? block(s, v) : !count ? empty(v) : v.w < 480 || count > v.w / 74 ? list(s, v) : standing(s, v)
      return { h: high, body: [body, total(s, v)] }
    },
    say: s => told(s).say,
    sign: s => told(s).sign,
  })
}
