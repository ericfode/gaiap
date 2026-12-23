{
  const { G } = globalThis
  const { cr, num, clamp, sum, ledger } = G

  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const whole = value => cr(G.snap(value, 100), { sign: true })
  const bare = value => cr(G.snap(Math.abs(value), 100))
  const money = value => num(value / 100, { sign: true })
  const toneOf = value => value < 0 ? 'short' : 'trade'
  const height = (bar, s) => lerp(s.week.mean, bar.each, s.split)
  const result = bar => `${bar.lost === null ? 'at most ' : ''}${bar.ships ? `${money(bar.each)} a ship` : money(bar.value)}`

  const missing = { name: 'Unexplained' }
  const flown = week => Object.values(week.bars).filter(bar => bar.ships && !bar.guard)
  const movable = week => week.told && flown(week).length > 1
  const ends = week => {
    const list = flown(week).toSorted((a, b) => a.each - b.each)
    return [list[0].name, list.at(-1).name]
  }
  const trip = ({ step, week, move }) => {
    if (!step || !movable(week)) return null
    const known = move && move.from !== move.to && [move.from, move.to].every(name => week.bars[name]?.ships && !week.bars[name].guard)
    return ledger.trade(week, ...known ? [move.from, move.to, move.ships] : [...ends(week), 1])
  }
  const listed = ({ week, step, move }) => {
    const way = trip({ week, step, move }), n = way ? way.ships * step : 0, at = way && week.bars[way.to].at
    const bars = Object.values(week.bars).map(bar => ({ ...bar, start: bar.start + (way && bar.at > at ? n : 0), leaves: bar.name === way?.from ? n : 0, arrives: bar.name === way?.to ? n : 0, sent: way?.ships }))
    return [...bars, ...week.gap ? [{ ...missing, value: week.gap, each: week.gap / week.spare, units: week.spare, start: week.units + n, at: bars.length, leaves: 0, arrives: 0 }] : []]
  }
  const third = (bar, lost) => lost ? [] : bar.leaves ? [`${num(bar.sent)} leave${bar.sent === 1 ? 's' : ''}`] : bar.arrives ? [`${num(bar.sent)} arrive${bar.sent === 1 ? 's' : ''}`] : bar.guard ? ['protects'] : bar.ships === 0 ? ['no ships'] : bar.ships || bar.common ? [] : ['ships?']

  const upright = (s, v) => {
    const { week, split } = s, bars = listed(s), size = 16, line = 20, more = sum(bars, bar => bar.arrives)
    const gaps = Math.max(1, bars.length - 1), space = Math.min(18, v.w * 0.16 / gaps) * split
    const unit = (v.w - (bars.length - 1) * space) / (week.units + more + (week.gap ? week.spare : 0)), scale = 220 / (week.up + week.down || 1)
    const shapes = bars.map(bar => {
      const each = bar.name === missing.name ? bar.each : height(bar, s), long = Math.max(Math.abs(each) * scale, 2)
      const peak = side => Math.max(each * side > 0 ? long : 0, (mark(s, bar) ?? 0) * side * scale * split)
      return { bar, each, x: bar.start * unit + bar.at * space, own: Math.max(bar.units * unit, 2), wide: Math.max((bar.units + bar.arrives) * unit, 2), top: each >= 0 ? -long : 0, long, peak }
    })
    const near = one => shapes.filter(two => two !== one && two.each < 0 === one.each < 0)
    const room = one => one.each < 0 ? one.x + one.wide - Math.max(0, ...near(one).filter(two => two.x < one.x).map(two => two.x + two.wide)) - 10 : Math.min(v.w, ...near(one).filter(two => two.x > one.x).map(two => two.x)) - one.x - 10
    const place = (one, side, placed, tight) => {
      const { bar } = one, lost = bar.name === missing.name, right = side < 0 || lost
      const value = lost ? money(bar.value) : result(bar), brief = tight && bar.at > 0 && G.width(value, size, 600) > room(one)
      const lines = [bar.name, brief ? value.replace(' a ship', '') : value, ...third(bar, lost)]
      const wide = Math.max(...lines.map((text, i) => G.width(text, size, i ? 600 : 800))), high = lines.length * line
      const x = clamp(right ? one.x + one.wide - wide : one.x, 0, Math.max(0, v.w - wide))
      const over = two => two.x < x + wide + 10 && two.x + two.wide > x - 10, long = one.peak(side)
      const hit = away => placed.find(two => over(two) && away < two.away + two.high + 8 && away + high > two.away - 8)
      let away = Math.max(0, ...shapes.filter(over).map(two => two.peak(side))) + 11
      for (let two = hit(away); two; two = hit(away)) away = two.away + two.high + 10
      return { bar, lines, high, wide, away, side, x, right, long, edge: right ? one.x + one.wide - 1 : one.x + 1 }
    }
    const own = shapes.filter(one => one.bar.name !== missing.name), gone = shapes.find(one => one.bar.name === missing.name)
    const settle = tight => {
      const lift = (list, side) => list.reduce((placed, one) => [...placed, place(one, side, placed, tight)], [])
      const up = lift(own.filter(one => one.each >= 0).toReversed(), 1), down = lift(own.filter(one => one.each < 0), -1)
      if (gone) [[up, 1], [down, -1]].map(([list, side]) => [list, place(gone, side, list)]).toSorted(([, a], [, b]) => a.away - b.away).slice(0, 1).forEach(([list, one]) => list.push(one))
      return [up, down]
    }
    const free = settle(false), [up, down] = free.flat().some(one => one.away > one.long + 20) ? settle(true) : free
    const deep = list => Math.max(0, ...list.map(one => one.away + one.high))
    const far = side => Math.max(0, ...shapes.map(one => one.peak(side))) + 4, zero = 96 + Math.max(week.up * scale + 4, far(1), deep(up))
    return { size, line, shapes, placed: [...up, ...down].toSorted((a, b) => a.bar.at - b.bar.at), zero, scale, h: zero + Math.max(week.down * scale + 4, far(-1), deep(down)) + 8 }
  }

  const slots = (total, first, many, x, y, wide, high, way) => {
    const along = way === 'h' ? wide : high, unit = along / total
    const at = (from, long) => way === 'h'
      ? `M${(x + from).toFixed(2)} ${y.toFixed(1)}h${long.toFixed(2)}v${high.toFixed(1)}h${(-long).toFixed(2)}z`
      : `M${x.toFixed(1)} ${(y + from).toFixed(2)}h${wide.toFixed(1)}v${long.toFixed(2)}h${(-wide).toFixed(1)}z`
    if (!(total > 1) || unit < 2.4) return at(first * unit, many * unit)
    const own = unit - Math.min(1.4, unit * 0.22)
    return G.range(Math.ceil(many - 0.001)).map(i => at((first + i) * unit, own * Math.min(1, many - i))).join('')
  }
  const comb = (bar, ...place) => slots(Math.round(bar.ships ?? 0) || 1, 0, Math.round(bar.ships ?? 0) || 1, ...place)
  const hollow = (x, y, wide, high) => G.box(x + 1, y + 1, wide - 2, high - 2, { fill: 'none', line: 'ink', size: 2, dash: '5 4' })
  const solid = ({ bar, each }, x, y, wide, high, way) => {
    if (bar.name === missing.name) return hollow(x, y, wide, high)
    const fill = bar.guard ? 'soft' : toneOf(each), n = bar.leaves
    if (bar.arrives) {
      const share = bar.arrives / bar.units, [dx, dy, w, t] = way === 'h' ? [wide, 0, wide * share, high] : [0, high, wide, high * share]
      return [G.shape(comb(bar, x, y, wide, high, way), { fill }), G.shape(slots(bar.arrives, 0, bar.arrives, x + dx, y + dy, w, t, way), { fill, fade: 0.4 })]
    }
    if (!n) return G.shape(comb(bar, x, y, wide, high, way), { fill })
    const inner = way === 'h' ? [x, y + (each < 0 ? 0 : 1), wide, high - 1] : [x + (each < 0 ? 1 : 0), y, wide - 1, high]
    return [n < bar.ships && G.shape(slots(bar.ships, 0, bar.ships - n, x, y, wide, high, way), { fill }), G.shape(slots(bar.ships, bar.ships - n, n, ...inner, way), { line: fill, size: 1.5 })]
  }
  const before = (s, bar) => s.week.last?.eachs[bar.name]
  const mark = (s, bar) => before(s, bar) == null ? null : clamp(before(s, bar), -s.week.down, s.week.up)
  const beyond = (s, bar) => Math.sign(before(s, bar) - mark(s, bar))
  const tip = (x, y, dx, dy) => [[-1, 1], [1, 1]].flatMap(([side, back]) => notch(x, y, x + side * 7 * Math.abs(dy) - back * 7 * dx, y + side * 7 * Math.abs(dx) - back * 7 * dy))
  const notch = (x0, y0, x1, y1) => [G.rule(x0, y0, x1, y1, { tone: 'ground', size: 5 }), G.rule(x0, y0, x1, y1, { tone: 'ink', size: 2 })]

  const standing = (s, v) => {
    const p = upright(s, v), seen = part(s.split, 0.6, 1), dim = one => s.look && s.look !== one.bar.name ? 0.35 : 1
    return {
      h: p.h,
      body: [
        p.shapes.map(one => G.group(solid(one, one.x, p.zero + one.top, one.own, one.long, 'h'), { fade: one.bar.name === missing.name ? seen : dim(one), k: `bar-${one.bar.name}` })),
        G.rule(0, p.zero, v.w, p.zero, { tone: 'ink', size: 2 }),
        p.shapes.filter(one => mark(s, one.bar) != null).map(one => {
          const y = p.zero - mark(s, one.bar) * p.scale, past = beyond(s, one.bar)
          return G.group(past ? tip(one.x + one.own / 2, y, 0, -past) : notch(one.x - 3, y, one.x + one.own + 3, y), { fade: seen, k: `mark-${one.bar.name}` })
        }),
        p.placed.map(one => {
          const last = one.side > 0 ? p.zero - one.away : p.zero + one.away + one.high - 5
          return G.group([
            one.away > one.long + 20 && G.rule(one.edge, p.zero - one.side * (one.long + 3), one.edge, p.zero - one.side * (one.away - 5), { tone: 'ink', size: 1.5 }),
            one.lines.map((text, i) => G.text(one.right ? one.x + one.wide : one.x, last - (one.lines.length - 1 - i) * p.line, text, { size: p.size, weight: i ? 600 : 800, at: one.right ? 'end' : 'start', tone: i === 1 && one.bar.value < 0 && one.bar.name !== missing.name && !one.bar.guard ? 'short' : i === 2 ? 'soft' : 'ink', halo: true })),
          ], { fade: seen * dim(one), k: `name-${one.bar.name}` })
        }),
        s.split === 1 && p.placed.filter(one => one.bar.name !== missing.name).map(one => {
          const shape = p.shapes.find(two => two.bar === one.bar), left = Math.min(shape.x, one.x) - 3, right = Math.max(shape.x + shape.wide, one.x + one.wide) + 3, reach = one.away + one.high
          return G.box(left, one.side > 0 ? p.zero - reach : p.zero, right - left, reach, { fill: 'transparent', tap: `look:${one.bar.name}`, on: one.bar.name === chosen(s), label: called(one.bar) })
        }),
      ],
    }
  }

  const chosen = s => trip(s)?.to ?? s.look
  const called = bar => `${bar.name}, ${bar.ships ? `${G.count(bar.ships, 'ship')}, ` : ''}${result(bar)}${bar.ships ? `, ${money(bar.value)} in all` : ''}`

  const lying = (s, v) => {
    const { week, split } = s, bars = listed(s), size = 16, thick = 210 / (week.units + (week.gap ? week.spare : 0) || 1)
    const wide = bar => Math.max(G.width(bar.name, size, 800), G.width(under(bar), size, 600)) + 10
    const most = bars.filter(bar => bar.each >= 0), least = bars.filter(bar => bar.each < 0), cut = v.w * 0.46
    const room = scale => Math.max(week.down * scale, ...most.map(bar => Math.min(cut, wide(bar)))) + Math.max(week.up * scale, ...least.map(bar => Math.min(cut, wide(bar))))
    let low = 0, high = v.w / (week.up + week.down || 1)
    for (const _ of G.range(24)) room((low + high) / 2) <= v.w ? low = (low + high) / 2 : high = (low + high) / 2
    const scale = low, zero = Math.max(week.down * scale, ...most.map(bar => Math.min(cut, wide(bar))))
    let y = 100
    const rows = bars.map(bar => {
      const lost = bar.name === missing.name, each = lost ? bar.each : height(bar, s), long = Math.max(Math.abs(each) * scale, 2), own = Math.max(bar.units * thick, 3), tall = own + bar.arrives * thick, row = Math.max(tall, lerp(tall, 42, split)) + 10 * split
      const at = { bar, lost, each, long, own, tall, y: y + (row - 10 * split - tall) / 2, mid: y + (row - 10 * split) / 2, row }
      y += row
      return at
    })
    return { zero, rows, scale, h: y + 6, cut, size }
  }
  const under = bar => bar.name === missing.name ? money(bar.value) : [result(bar), ...third(bar)].join(', ')

  const list = (s, v) => {
    const p = lying(s, v), seen = part(s.split, 0.6, 1), dim = one => s.look && s.look !== one.bar.name ? 0.35 : 1
    return {
      h: p.h,
      body: [
        p.rows.map(one => {
          const place = [one.each < 0 ? p.zero - one.long : p.zero, one.y, one.long, one.own]
          return G.group(solid(one, ...place, 'v'), { fade: one.lost ? seen : dim(one), k: `bar-${one.bar.name}` })
        }),
        G.rule(p.zero, 92, p.zero, p.h, { tone: 'ink', size: 2 }),
        p.rows.filter(one => mark(s, one.bar) != null).map(one => {
          const x = p.zero + mark(s, one.bar) * p.scale, past = beyond(s, one.bar)
          return G.group(past ? tip(x, one.y + one.own / 2, past, 0) : notch(x, one.y - 3, x, one.y + one.own + 3), { fade: seen, k: `mark-${one.bar.name}` })
        }),
        p.rows.map(one => {
          const right = one.bar.each < 0, x = right ? p.zero + 9 : p.zero - 9, at = right ? 'start' : 'end', value = under(one.bar)
          return G.group([
            G.text(x, one.mid - 3, shorter(one.bar.name), { size: p.size, weight: 800, at, room: right ? v.w - x : x, halo: true }),
            G.text(x, one.mid + 15, [value, value.replace('at most ', '\u2264'), value.replace(' a ship', ''), money(one.bar.ships ? one.bar.each : one.bar.value)], { size: 15, weight: 600, at, room: right ? v.w - x : x, tone: right && !one.lost && !one.bar.guard ? 'short' : 'ink', halo: true }),
          ], { fade: seen * dim(one), k: `name-${one.bar.name}` })
        }),
        s.split === 1 && p.rows.filter(one => !one.lost).map(one => G.box(0, one.mid - Math.max(one.tall, 44) / 2, v.w, Math.max(one.tall, 44), { fill: 'transparent', tap: `look:${one.bar.name}`, on: one.bar.name === chosen(s), label: called(one.bar) })),
      ],
    }
  }
  const shorter = name => [name, ...G.range(Math.max(0, name.length - 4)).map(i => `${name.slice(0, name.length - 2 - i).trim()}\u2026`)]

  const total = (s, v) => {
    const { week } = s, sure = week.flat ? week.says : week.told ? week.says ?? week.earned : null
    const most = week.unsure.length > 0 || week.doubts.some(doubt => doubt.kind === 'stock'), name = `${week.example ? 'Example week' : 'Your week'}${most ? ' at most' : ''}`
    const big = sure === null ? 'No total yet' : `${money(sure)}\u00a0cr`, size = Math.min(v.w < 480 ? 40 : 46, v.w * 40 / G.width(big, 40, 800))
    return G.group([
      G.text(0, size * 0.84, big, { size: sure === null ? size * 0.7 : size, weight: 800, tone: sure === null ? 'soft' : 'ink' }),
      G.text(0, size * 0.84 + 26, `${name}${week.ships ? `, ${G.count(Math.round(week.ships), 'ship')}` : ''}`, { size: 16, weight: 600 }),
      week.change !== null && week.last && G.text(0, size * 0.84 + 46, [`${money(week.change)} cr against last week, the thin lines`, `${money(week.change)} against last week`], { size: 15, tone: 'soft', room: v.w }),
    ], { k: 'total' })
  }
  const block = (s, v) => {
    const long = 120, y = s.week.mean < 0 ? 96 : 96 + long
    return { h: 96 + long + 8, body: [G.shape(comb(s.week, 0, 96, v.w, long, 'h'), { fill: toneOf(s.week.mean), k: 'block' }), G.rule(0, y, v.w, y, { tone: 'ink', size: 2 })] }
  }
  const empty = v => ({ h: 200, body: [G.rule(0, 160, v.w, 160, { tone: 'ink', size: 2 }), G.text(v.w / 2, 120, 'Your jobs will stand here', { size: 18, weight: 700, at: 'middle', tone: 'soft' })] })

  const few = names => names.length > 3 ? `${names.slice(0, 2).join(', ')} and ${names.length - 2} more` : G.list(names)
  const said = (...parts) => parts.filter(Boolean).join(' ')
  const did = value => value < 0 ? `lost ${bare(value)}` : `brought ${bare(value)}`
  const story = bar => {
    const spent = `${bare(bar.out)} went out, ${bare(bar.back)} came back`
    return `${spent}${bar.lost ? `, ships worth ${bare(bar.lost)} were lost` : ''}${bar.kept ? `, goods for ${bare(bar.kept)} ${bar.kept < 0 ? 'came from another job or the shelf' : 'went to another job or the shelf'}` : ''}.`
  }
  const looked = (bar, week) => {
    const then = week.last?.eachs[bar.name]
    if (bar.guard) return {
      sign: { state: 'holds', word: bar.name, figure: whole(bar.value), note: 'It protects and sells nothing, so nobody judges it by its credits.', act: [`guard:${bar.name}`, 'No, it should earn'] },
      say: said(story(bar), 'Judge it by the ships it saves.'),
    }
    if (bar.value < 0 && !bar.back && bar.ships) return {
      sign: { state: 'short', word: bar.name, figure: whole(bar.value), note: `${G.count(bar.ships, 'ship')}, ${whole(bar.each)} each.`, act: [`guard:${bar.name}`, 'It only protects'] },
      say: said(story(bar), then != null && `Last week a ship ${did(then)}.`),
    }
    return {
      sign: { state: bar.value < 0 ? 'short' : 'funded', word: bar.name, figure: whole(bar.value), note: bar.ships ? `${G.count(bar.ships, 'ship')}, ${whole(bar.each)} each.` : bar.ships === 0 ? 'No ships of its own.' : 'Write its ships to see what one brings.', act: bar.ships === null ? [`fix:${bar.name}:ships`, 'Write them'] : null },
      say: said(story(bar), then != null && `Last week a ship ${did(then)}.`),
    }
  }

  const either = ({ was, value }) => `${G.amount(Math.abs(was))} or ${cr(Math.abs(value))}`
  const slips = {
    swap: one => ['Two digits swapped?', `${either(one)}: the second closes the gap exactly.`],
    zero: one => ['One zero wrong?', `${either(one)}: the second closes the gap exactly.`],
    side: one => ['On the wrong side?', `${cr(one.was)} on the other side closes the gap exactly.`],
    twice: one => ['Counted twice?', `Without these ${cr(one.was)} the gap is gone.`],
    again: one => ['Paid twice?', `The gap is exactly these ${cr(one.was)} once more.`],
    replaced: one => ['Was a lost ship replaced?', `${one.job} lost one for ${cr(one.value - one.was)}. Written under Ships bought too, the gap is gone.`],
    goods: one => ['Who paid for the goods?', `${one.job} kept goods for ${cr(one.value - one.was)}. Written under Went out too, the gap is gone.`],
  }
  const cellOf = one => one.why === 'replaced' ? ['w', 'bought'] : [one.job, one.key]
  const placeOf = one => {
    const [job, key] = cellOf(one)
    return job === 'w' ? ledger.accounts[key] : `${job}, ${ledger.titles[key]}`
  }
  const usual = gap => gap < 0 ? 'Usually it is fuel on the way, tax, goods bought ahead or a pilot who did not answer.' : 'Usually it is a loan, a sold ship or a sale nobody wrote down.'

  const checked = week => {
    if (!week.known) return 'Add the wallet before and after to see whether something is missing.'
    if (!week.gap) return 'The wallet agrees.'
    const what = `${bare(week.gap)} ${week.gap < 0 ? 'is missing' : 'arrived that no job explains'}`, [slip] = week.suspects
    if (slip) return `${what}. ${placeOf(slip)}: ${slips[slip.why](slip)[1]}`
    return `${what}, too little to ${week.first.minor ? 'matter' : 'change that'}.`
  }
  const swapped = week => week.doubts.some(doubt => doubt.kind === 'replaced') && `You bought ships for ${bare(week.doubts.find(doubt => doubt.kind === 'replaced').value)} and lost none. Did one replace a lost ship?`

  const kept = ({ from, to, ships, moved, stay, sits, blank, change, due, lost, before, tide, came, old }) => {
    if (blank) return { sign: { state: 'unknown', word: 'Did the ships move?', note: `Write the ships of ${blank}.`, act: [`fix:${blank}:ships`, 'Go there'] }, say: `You wrote down ${G.count(ships, 'ship')} from ${from} to ${to}.` }
    if (!moved && !stay) return { sign: { state: 'unknown', word: `${from} has no ships left`, note: `${to} got none of them.`, act: ['forget', 'Drop this plan'] }, say: `You wrote down ${G.count(ships, 'ship')} from ${from} to ${to}.` }
    if (!moved) return { sign: { state: 'unknown', word: 'Not done yet', note: `${from} still has ${G.count(stay, 'ship')}, ${to} has ${num(sits)}.`, act: ['forget', 'Drop this plan'] }, say: `You wrote down ${G.count(ships, 'ship')} from ${from} to ${to}.` }
    const part = moved < ships && `${num(moved)} of ${G.count(ships, 'ship')} moved.`, note = said(part, `Promised: ${whole(due)}${lost.length || before.length ? ', lost ships aside' : ''}.`), figure = whole(change)
    const gone = [...lost.map(one => `the ship lost on ${one.name}, ${bare(one.value)}`), ...before.map(name => `last week\u2019s lost ship on ${name}`)], aside = gone.length > 0 && `Left out: ${G.list(gone)}.`
    const each = `A ship on ${to} ${did(came)}, on ${from} it ${did(old)}.`, both = `${from} and ${to} together, against last week.`
    if (tide === 'down' && change < due * 0.8) return { sign: { state: 'holds', word: 'A weak week for all', figure, note }, say: said(both, 'Every job brought less a ship, so this week cannot judge the move. Leave the ships there for one more.', aside) }
    if (change >= due * 0.8 && change > 0) return { sign: { state: 'funded', word: 'The move worked', figure, note }, say: said(both, each, tide === 'up' ? 'Every job rose this week, so part of it is the week.' : part ? 'Send the rest.' : 'Send the next one.', aside) }
    if (change > 0) return { sign: { state: 'holds', word: 'Less than promised', figure, note }, say: said(both, each, tide === 'up' && 'Every job rose this week, so even less of it is the move.', 'Send no more for now.', aside) }
    return { sign: { state: 'short', word: 'The move did not pay', figure, note }, say: said(both, each, `Ask what happened on ${to}, or take them back.`, aside) }
  }

  const outlook = week => {
    const bars = Object.values(week.bars), worst = week.bars[week.first?.name], ranked = flown(week).toSorted((a, b) => b.each - a.each), [best] = ranked, weak = ranked.at(-1)
    if (week.wrong) return { sign: { state: 'unknown', word: 'Check one cell', note: week.wrong, act: week.mend ? week.mend : week.wrongAt ? [`fix:${week.wrongAt.job}:${week.wrongAt.key}`, 'Go there'] : null }, say: 'The picture waits for it.' }
    if (week.flat) return { sign: { state: 'unknown', word: 'Which job earned it?', figure: whole(week.says) }, say: 'One number for the whole faction cannot tell. Write what each job spent and what came back.' }
    if (!bars.length && !week.empty.length) return { sign: { state: 'unknown', word: 'Start with one job', note: 'Its ships, what it spent and what came back.' }, say: 'Add the wallet before and after, and you see whether your list is complete.' }
    if (!week.told) {
      const [{ job, key }] = week.empty
      return { sign: { state: 'unknown', word: `Fill in ${few(week.blank)}`, note: `${ledger.titles[key]} is still empty.`, act: [`fix:${job}:${key}`, 'Go there'] }, say: 'Write 0 if it was nothing. Without it there is no total, and nobody knows which job to look at first.' }
    }
    if (week.numbered.length) {
      const [{ job, ships }] = week.numbered
      return { sign: { state: 'unknown', word: 'What had it cost?', note: `${job}, Lost ships: ${num(ships)} looks like a number of ships. Write their price.`, act: [`fix:${job}:lost`, 'Go there'] }, say: 'One lost ship can turn the best job into the worst.' }
    }
    if (week.unsure.length) return { sign: { state: 'unknown', word: 'Did a ship get lost?', note: `Write what it had cost, or 0, for ${few(week.unsure)}.`, act: ['safe', 'No, none'] }, say: 'One lost ship can turn the best job into the worst.' }

    const [doubt] = week.doubts
    if (doubt?.kind === 'stock') return { sign: { state: 'unknown', word: 'Is anything left?', figure: bare(doubt.value), note: `These goods lay with ${doubt.job} at the start.`, act: [`sold:${doubt.job}`, 'All sold or used'] }, say: 'Goods that are gone were not free, so they count against the money that came back. Some left? Write the difference under Unsold goods.' }
    if (doubt?.kind === 'loan') return { sign: { state: 'unknown', word: `Is ${doubt.job} a job?`, figure: whole(doubt.value), note: 'Lent, given or paid ahead is not earned.', act: [`loan:${doubt.job}`, 'Move it to the wallet'] }, say: `Without it the jobs brought ${whole(week.earned - doubt.value)} instead of ${whole(week.earned)}.` }
    if (doubt?.kind === 'goods') return { sign: { state: 'unknown', word: doubt.job, figure: whole(doubt.value), note: 'Nothing came back yet.', act: [`shelf:${doubt.job}`, 'Count unsold goods'] }, say: 'Goods still in store, or used by another job, are not lost. Write what they cost, or 0. Does it only protect? Tap its bar.' }
    if (week.first.look === 'gap') {
      const [slip] = week.suspects, why = week.first.loss ? 'It could change which job lost most.' : 'It could change which job is best.'
      const [ask, close] = slip ? slips[slip.why](slip) : []
      return slip
        ? { sign: { state: 'short', word: 'Find this first', figure: bare(week.gap), note: `${placeOf(slip)}. ${ask}`, act: [`fix:${cellOf(slip).join(':')}`, 'Go there'] }, say: said(close, why) }
        : { sign: { state: 'short', word: 'Find this first', figure: bare(week.gap), note: week.gap < 0 ? 'The wallet has less than the jobs say.' : 'The wallet has more than the jobs say.' }, say: said(why, usual(week.gap)) }
    }
    if (week.last?.promise) {
      const { sign, say } = kept(week.last.promise)
      return { sign, say: said(say, worst?.value < 0 && `Then look at ${worst.name}, it lost ${bare(worst.value)}${worst.lost && worst.value + worst.lost > 0 ? ' with its lost ship' : ''}.`) }
    }
    if (!worst) return { sign: { state: 'holds', word: 'These jobs protect', figure: whole(week.says ?? week.earned), note: 'None of them is there to sell.' }, say: checked(week) }
    if (worst.value < 0) {
      const alone = worst.lost && worst.value + worst.lost > 0 && `Without its lost ships it would show ${whole(worst.value + worst.lost)}.`
      return { sign: { state: 'short', word: worst.name, figure: whole(worst.value), note: 'Look here first.', act: worst.kept === null ? [`shelf:${worst.name}`, 'Count unsold goods'] : null }, say: said(alone, checked(week), swapped(week)) }
    }
    const spread = ranked.length > 1 && `A ship brought ${bare(best.each)} on ${best.name} and ${bare(weak.each)} on ${weak.name}.`
    return { sign: { state: 'holds', word: 'No job lost money', figure: whole(week.says ?? week.earned), note: spread ? `A ship brings least on ${weak.name}.` : ranked.length ? 'One job alone has nothing to compare.' : 'Write the ships of each job.', act: spread && weak.kept === null ? [`shelf:${weak.name}`, 'Count unsold goods'] : null }, say: said(spread || !ranked.length && 'Then you see what one ship brings.', checked(week), swapped(week)) }
  }

  const planned = ({ from, to, ships, each, gain }, week) => {
    const less = week.bars[from].each, word = `Move ${G.count(ships, 'ship')}`, noted = week.promise && ['from', 'to', 'ships'].every(key => week.promise[key] === { from, to, ships }[key])
    if (gain <= 0) return { sign: { state: 'short', word, figure: whole(gain), note: `From ${from} to ${to}.` }, say: `A ship brings less on ${to} than on ${from}. Tap another job to send them there.` }
    return {
      sign: { state: 'funded', word, figure: whole(gain), note: `At most, a week. From ${from} to ${to}.${noted ? ' Written down.' : ''}`, act: noted ? null : ['promise', 'Write it down'] },
      say: `On ${to} a ship ${did(each)}, on ${from} it ${did(less)}. Buyers may run out, so send one or two first. Tap another job to send them there.`,
    }
  }

  const told = s => {
    const way = trip({ ...s, step: Math.round(s.step) })
    return way && !s.week.wrong ? planned(way, s.week) : s.week.bars[s.look] ? looked(s.week.bars[s.look], s.week) : outlook(s.week)
  }
  const plans = (week, from, to, ships) => {
    const move = ledger.trade(week, from, to, ships)
    return { move, sent: move.ships }
  }

  G.figure('own', {
    claim: 'Your own week, job by job',
    rule: ['405', '805', '1004'],
    layout: 'own',
    state: { split: 1, look: '', step: 0, sent: 1, move: null, week: ledger.reckon({ jobs: [] }) },
    enter: () => [{ set: { split: 0 }, ms: 700 }, { set: { split: 1 }, ms: 1500 }],
    pick: {
      step: (now, value) => value && movable(now.week) ? { set: { step: 1, look: '', ...plans(now.week, ...ends(now.week), 1) }, ms: 700 } : { set: { step: 0, look: '' }, ms: 500 },
      sent: (now, value) => {
        const { from, to } = trip(now)
        return { set: plans(now.week, from, to, value), ms: 300 }
      },
    },
    tap: {
      look: (now, name) => {
        const way = trip(now)
        if (!way) return { set: { look: now.look === name ? '' : name }, ms: 200 }
        if (name === way.from || !now.week.bars[name].ships || now.week.bars[name].guard) return null
        return { set: name === way.to ? plans(now.week, way.to, way.from, way.ships) : plans(now.week, way.from, name, way.ships), ms: 400 }
      },
    },
    draw(s, v) {
      const count = Object.keys(s.week.bars).length
      const { h: high, body } = s.week.flat ? block(s, v) : !count ? empty(v) : v.w < 480 || count > v.w / 74 ? list(s, v) : standing(s, v)
      return { h: high, body: [body, total(s, v)] }
    },
    controls: s => {
      const way = trip(s)
      return movable(s.week) && !s.week.wrong ? [
        { kind: 'choice', key: 'step', label: 'What the picture shows', quiet: true, options: [[0, 'This week'], [1, 'Try a move']] },
        way && { kind: 'count', key: 'sent', label: 'Ships', min: 1, max: Math.max(1, Math.floor(s.week.bars[way.from].ships)), show: () => num(way.ships) },
      ].filter(Boolean) : []
    },
    say: s => told(s).say,
    sign: s => told(s).sign,
    moves: trip,
  })
}
