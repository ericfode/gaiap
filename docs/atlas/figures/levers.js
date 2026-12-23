{
  const { G } = globalThis
  const { cr, num, clamp, sum, range, lantern: L } = G

  const percent = 10, hold = 20, [least, most] = [10, 30], week = 7 * 24 * 60, plates = 10
  const mean = amounts => sum(amounts) / amounts.length
  const raise = amounts => {
    const usual = mean(amounts), poor = amounts.filter(amount => amount < usual)
    return { count: amounts.length, usual, poor: poor.length, lack: Math.round(sum(poor, amount => usual - amount)) }
  }

  const lines = L.jobs.filter(job => job.trips).flatMap(job => {
    const trips = G.trips(job)
    return G.steps(job).flatMap(({ kind, name, place, total }, i) => {
      const amounts = trips.map(trip => trip.parts[i]).filter(Boolean)
      return kind === 'sales' ? [{ job, name, place, total, amounts, ...raise(amounts) }] : []
    })
  })
  const kept = lines.filter(line => line.job.id !== 'outer').toSorted((a, b) => b.lack - a.lack)
  const plate = lines.find(line => line.job.id === 'exchange'), second = kept[1]
  const unlucky = raise(second.amounts.toSorted((a, b) => a - b).slice(0, -1))
  const flying = sum(L.jobs, job => job.net), tenth = centi => centi * percent / 100

  const landings = () => {
    let seed = 37
    const roll = () => (seed = seed * 48271 % 2147483647) / 2147483647
    const luck = () => roll() + roll() + roll() + roll() - 2
    const bunched = Math.round(plate.count * 0.32), ticks = week * 6
    const near = range(bunched).map(() => 6 + Math.round(-33 * Math.log(1 - roll())))
    const loose = range(plate.count - bunched).map(() => 0.18 + roll() ** 1.4)
    const room = ticks - sum(near), far = loose.map(x => Math.floor(x * room / sum(loose))), over = room - sum(far)
    const gaps = [...near, ...far.map((gap, i) => gap + (i < over ? 1 : 0))]
    const ranked = gaps.map(gap => ({ gap, score: Math.min(gap / (hold * 6), 1) * 1.3 + luck() })).toSorted((a, b) => a.score - b.score)
    const cheapest = range(plate.count).toSorted((a, b) => plate.amounts[a] - plate.amounts[b])
    return cheapest.map((trip, i) => ({ trip, amount: plate.amounts[trip], seconds: ranked[i].gap * 10 })).toSorted((a, b) => a.trip - b.trip)
  }
  const loads = landings()
  const waited = (from, to = Infinity) => {
    const list = loads.filter(({ seconds }) => seconds >= from * 60 && seconds < to * 60)
    return { count: list.length, usual: Math.round(mean(list.map(load => load.amount))), minutes: Math.round(sum(list, load => load.seconds) / 60) }
  }
  const split = limit => {
    const early = waited(0, limit), late = waited(limit), less = late.usual - early.usual
    return { early, late, less, gain: early.count * less }
  }
  const found = split(hold), { early, late, less, gain } = found
  const sent = L.room.find(room => room.job === plate.job.id).ships, more = plate.count + sent * plate.job.trips / plate.job.ships
  const queue = loads.reduce(({ due, free, waiting }, { seconds }) => {
    const here = due + seconds, land = Math.max(here, free)
    return { due: here, free: land + hold * 60, waiting: waiting + land - here }
  }, { due: 0, free: hold * 60, waiting: 0 })
  const waiting = Math.round(queue.waiting / 60), patience = Math.round(waiting / plate.job.ships)
  L.landings = { limit: hold, week, plates, loads, more, waiting, ...found }

  const sales = [...kept, ...lines.filter(line => !kept.includes(line))].flatMap(line => {
    let rank = 0
    return line.amounts.map((amount, i) => {
      const weak = kept.includes(line) && amount < line.usual
      return { line, weak, rank: weak ? rank++ : 0, amount, minutes: line === plate ? loads[i].seconds / 60 : null }
    })
  }).map((sale, i, all) => ({ ...sale, at: i, wait: i / all.length }))
  const ours = sales.filter(sale => sale.line === plate), others = sales.filter(sale => sale.line !== plate)

  const ease = t => t * t * (3 - 2 * t)
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)

  const matrix = (count, { x, y, w, h }) => {
    const fair = Math.max(1, Math.sqrt(count * h / w)), wide = rows => Math.ceil(count / rows), missing = rows => rows - count / wide(rows)
    const [rows] = range(5, Math.max(1, Math.round(fair) - 2)).toSorted((a, b) => missing(a) + Math.abs(a - fair) * 0.4 - missing(b) - Math.abs(b - fair) * 0.4), across = wide(rows)
    return i => [x + (i % across + 0.5) * w / across, y + h - (Math.floor(i / across) + 0.5) * h / rows]
  }

  const plan = w => {
    const tall = w < 640, big = w >= 900, h = tall ? 390 : 424
    const [left, right] = tall ? [55, 55] : big ? [112, 104] : [84, 80]
    const base = h - 48, top = tall ? 50 : 56, slot = w / kept.length
    const wide = w * (tall ? 0.46 : 0.36), edge = tall ? 0 : w * 0.07
    const pile = (x, centi) => {
      const high = centi / L.kinds.sales * (base - (tall ? 60 : 80))
      return { x, w: wide, h: high, y: base - high }
    }
    const columns = new Map(kept.map((line, i) => {
      const high = line.lack / plate.lack * (base - (big ? 48 : 36)), inner = slot * (tall ? 0.72 : 0.66)
      return [line, { x: slot * (i + 0.5) - inner / 2, w: inner, h: high, y: base - high }]
    }))
    return {
      tall, w, h, left, base, top, slot, columns, minute: (w - left - right) / 89, credit: (base - top) / 112,
      prices: pile(edge, L.kinds.sales), flying: pile(w - edge - wide, flying),
      dot: tall ? 2.6 : big ? 4.6 : 3.7, ring: tall ? 2.6 : 3.4, bit: tall ? 1.6 : big ? 3 : 2.4,
      text: tall ? clamp(w / 24.6, 13, 14) : 16, name: tall ? 15 : 18, large: tall ? 24 : big ? 38 : 30, mean: tall ? 17 : big ? 30 : 23,
    }
  }
  const across = (p, minutes) => p.left + minutes * p.minute
  const up = (p, centi) => p.base - (centi / plates / 100 - 26) * p.credit

  const seats = p => {
    const heap = matrix(sales.length, p.prices), inside = new Map(kept.map(line => [line, matrix(line.poor, p.columns.get(line))]))
    return {
      heap: sale => heap(sale.at),
      column: ({ line, weak, rank }) => weak ? inside.get(line)(rank) : [p.columns.has(line) ? p.columns.get(line).x + p.columns.get(line).w / 2 : p.w, p.base],
      cloud: ({ minutes, amount }) => [across(p, minutes), up(p, amount)],
    }
  }
  const between = ([x0, y0], [x1, y1], t) => [lerp(x0, x1, t), lerp(y0, y1, t)]

  const settle = ({ heap, column }, step) => sale => between(heap(sale), column(sale), ease(part(step, sale.wait * 0.4, 0.6 + sale.wait * 0.4)))
  const travel = (p, { heap, column, cloud }, step, limit, now) => {
    const spread = sale => between(column(sale), cloud(sale), ease(part(step - 1, 0.08 + sale.wait * 1.6, 0.56 + sale.wait * 1.6)))
    const space = sale => {
      const [x, y] = cloud(sale), { minutes, amount } = sale
      if (minutes >= limit) return [x, y]
      const late = (1 - minutes / limit) * 0.5, t = part(step - 2, late, late + 0.5), gone = ease(part(t, 0, 0.8))
      return [lerp(x, across(p, limit + minutes * 0.75), gone), lerp(y, up(p, amount + now.less), ease(part(t, 0.3, 1))), gone]
    }
    return step < 1 ? settle({ heap, column }, step) : step < 2 ? spread : space
  }

  const beads = (spots, size, tone, k, fade) => spots.length > 0 && fade > 0 && G.shape(spots.map(([x, y]) => `M${x.toFixed(1)} ${y.toFixed(1)}h.01`).join(''), { line: tone, size, k, fade })

  const dots = ({ p, seat, step, plated }) => {
    const size = lerp(p.bit, p.dot, part(step, 1, 1.8)) * 2, hollow = part(step, 2, 2.25), layers = 8
    const rest = 1 - part(step, 0.1, 0.6), strong = step < 1 ? rest : part(step, 1.05, 1.4)
    return [
      [[true, 1 - part(step, 1, 1.3)], [false, rest]].map(([weak, fade]) => beads(others.filter(sale => sale.weak === weak).map(settle(seat, step)), p.bit * 2, 'trade', `sales-${weak}`, fade)),
      range(layers).map(i => {
        const layer = plated.filter(({ at }) => at % layers === i), spots = list => list.map(({ spot }) => spot)
        return [[true, 1], [false, strong]].map(([weak, fade]) => {
          const list = spots(layer.filter(sale => sale.weak === weak)), k = `plate-${i}-${weak}`
          return [beads(list, size + 1.8, 'ground', `${k}-edge`, fade * part(step, 1.2, 1.8)), beads(list, size, 'trade', k, fade)]
        }).concat([beads(spots(layer.filter(({ soon }) => soon)), (size - p.ring) * hollow, 'ground', `plate-${i}-open`, Math.ceil(hollow))])
      }),
    ]
  }

  const signed = centi => num(centi / 100, { sign: true })
  const each = centi => Math.round(centi / plates / 100)
  const cheaper = ({ early, late }) => each(late.usual) - each(early.usual)
  const piles = ({ p, step }) => G.group([[p.prices, 'trade', L.kinds.sales, 'better prices'], [p.flying, 'ink', flying, 'more flying']].map(([box, tone, centi, name]) => [
    G.box(box.x, box.y, box.w, box.h, { fill: 'none', line: tone, size: 2 }),
    G.text(box.x, box.y - 13, `${percent}% ${name}`, { size: p.name, weight: 700 }),
    G.text(box.x, box.y - 18 - p.name, signed(tenth(centi)), { size: p.large, weight: 800 }),
  ]), { fade: 1 - part(step, 0, 0.3), k: 'piles' })

  const columns = ({ p, step }) => G.group(kept.map(line => {
    const { x, y, w, h } = p.columns.get(line), mid = x + w / 2, size = line === plate && !p.tall ? p.mean : p.text, wide = G.width(line.name, p.text, 800)
    return [
      G.box(x, y, w, h, { fill: 'none', line: 'trade', size: 2 }),
      G.text(mid, y - 10, num(line.lack / 100), { size, weight: 800, at: 'middle' }),
      G.text(mid, p.base + 23, line.name, { size: p.text, weight: 800, at: 'middle' }),
      G.rule(mid - wide / 2, p.base + 27, mid + wide / 2, p.base + 27, { tone: 'trade', size: 2 }),
      step === 1 && G.box(mid - p.slot / 2 + 1, y - 28, p.slot - 2, h + 62, { fill: 'transparent', tap: `open:${line.job.id}`, label: `Open ${line.job.name}`, tip: `${line.job.name}: ${line.poor} of ${line.count} sales paid less than ${num(line.usual / 100)}\u00a0cr` }),
    ]
  }), { fade: part(step, 0.75, 1) * (1 - part(step, 1, 1.3)), k: 'columns' })

  const ground = ({ p, step, limit }) => G.box(p.left, p.top, limit * p.minute, p.base - p.top, { fill: 'zone', fade: part(step, 1.5, 1.9), k: 'soon' })

  const level = (from, to, y, fade, k) => G.group(G.rule(from, y, to, y, { tone: 'ink', size: 4 }), { fade, k })

  const scale = ({ p, step, limit, now, plated }) => {
    const seen = part(step, 1.6, 2), held = part(step, 2, 2.15), low = seen * (1 - part(step, 2.3, 2.7)), x = across(p, limit), end = across(p, 89)
    const early = plated.filter(({ soon }) => soon), gone = step > 2 ? mean(early.map(({ spot }) => spot[2])) : 0
    const height = step > 2 ? mean(early.map(({ spot }) => spot[1])) : up(p, now.early.usual)
    const mark = (at, x, centi, under, tone) => [
      G.text(x, up(p, centi) + p.mean * 0.35, `${each(centi)}\u00a0cr`, { size: p.mean, weight: 800, at }),
      G.text(x, up(p, centi) + p.mean * 0.35 + p.text + 4, under, { size: p.text, weight: 600, at, tone }),
    ]
    return [
      level(x, end, up(p, now.late.usual), seen, 'high'), level(lerp(p.left, x, gone), lerp(x, across(p, limit * 1.75), gone), height, seen, 'low'),
      G.group(mark('end', p.left - 8, now.early.usual, `${cheaper(now)} less`, 'short'), { fade: low, k: 'cheap' }),
      G.group(mark('start', end + 8, now.late.usual, 'a plate', 'ink'), { fade: seen, k: 'usual' }),
      G.group([
        G.rule(x, lerp(27, 8, held), x, p.base, { tone: 'ink', size: 2.5 }),
        G.axis(p.left, end, p.base, [0, limit, 40, 60, 80].map(at => ({ at: across(p, at), label: num(at), strong: at === limit })), { title: 'minutes since the last load landed' }),
      ], { fade: seen, k: 'scale' }),
      G.knob(x, 27, { r: 14, grab: 'limit', label: 'Minutes since the last load', said: `${limit} minutes`, now: limit, low: least, high: most, fade: seen * (1 - held) }),
    ]
  }

  const heads = ({ p, step, limit, now, plated }) => {
    const seen = part(step, 1.7, 2), x = across(p, limit), crossed = plated.filter(({ soon, spot }) => soon && spot[0] >= x).length
    const gain = `${signed(now.gain * crossed / now.early.count)}\u00a0cr`, waited = now.late.count + crossed, clear = step > 2.1 ? p.w - G.width(gain, p.large, 800) - x - 34 : Infinity
    const pair = (at, x, y, head, under, room) => [G.text(x, y, head, { size: p.name, weight: 800, at, room }), G.text(x, y + p.text + 5, under, { size: p.text, weight: 600, at, room })]
    return [
      G.group(pair('end', x - 24, 22, [G.count(now.early.count - crossed, 'load'), num(now.early.count - crossed)], ['right behind', 'behind'], x - 22), { fade: seen * (1 - part(step, 2.6, 2.9)), k: 'soon-head' }),
      G.group(pair('start', x + 24, 22, G.fit([G.count(waited, 'load'), num(waited)], clear, p.name, 800), step < 3 ? 'after a wait' : 'spaced out'), { fade: seen, k: 'late-head' }),
      G.group(pair('middle', across(p, limit / 2), (p.top + p.base) / 2, 'Wait', [`${limit} minutes`, `${limit} min`], limit * p.minute - 6), { fade: part(step, 2.85, 3), k: 'wait' }),
      G.group([
        G.text(p.w, p.large * 0.8, gain, { size: p.large, weight: 800, at: 'end', tone: 'build' }),
        G.text(p.w, p.large * 0.8 + p.text + 8, 'projected, a week', { size: p.text, weight: 600, at: 'end' }),
        !p.tall && G.text(p.w, p.large * 0.8 + p.text * 2 + 15, `${G.count(now.early.count, 'load')}, ${cr(now.less)} more each`, { size: p.text, weight: 600, at: 'end' }),
      ], { fade: part(step, 2.1, 2.3), k: 'gain' }),
    ]
  }

  const scenes = [
    () => [{ state: 'funded', word: 'Push the prices', figure: cr(G.snap(tenth(L.kinds.sales), 100), { sign: true }), note: 'Estimate. More flying costs more, too.' },
      `If every sale paid ${percent}% more, the week would grow by ${num(tenth(L.kinds.sales) / 100)}. If every job flew ${percent}% more, by ${num(tenth(flying) / 100)}.`],
    () => [{ state: 'unknown', word: 'Look at plate', figure: cr(G.snap(plate.lack, 100)), note: 'What its cheap loads lack to reach the average.' },
      'Each dot is a sale that paid less than the average of its kind. The columns add up what they lack, and plate lacks most.'],
    (now, limit) => [{ state: 'short', word: 'Too close together', figure: `${cheaper(now)}\u00a0cr less`, note: 'On average, for a plate right behind another ship.' },
      `One dot is one load of ${G.word(plates)} plates. The ${now.early.count} that landed within ${limit} minutes of the last sold at ${each(now.early.usual)} cr a plate, the other ${now.late.count} at ${each(now.late.usual)}.`],
    () => [{ state: 'funded', word: `Leave ${hold} minutes`, figure: cr(G.snap(gain, 100), { sign: true }), note: 'Between two plate loads at Aurora. Projected, a week.' },
      `Let each ship wait until ${hold} minutes after the last. That costs it ${patience} minutes a week and leaves room for the ${sent} more ships. They sell to other buyers, so both gains hold.`],
  ]
  const told = ({ step, limit }) => scenes[Math.round(step)](split(Math.round(limit)), Math.round(limit))

  const row = (name, { count, usual, minutes }) => [name, num(count), cr(usual), cr(usual / plates), num(minutes), '', '', '', '']
  const span = (name, count) => [name, num(count), '', '', num(count * hold), '', '', '', '']
  const kind = (name, { count, usual, poor, lack, total }) => [name, num(count), cr(Math.round(usual)), '', '', cr(total), cr(Math.round(tenth(total))), num(poor), cr(lack)]
  const numbers = [
    row(`Plate loads within ${hold} minutes of the last`, early),
    row(`Plate loads after ${hold} minutes or more`, late),
    ['How much less', '', cr(less), cr(less / plates), '', '', '', '', ''],
    [`Projected gain, ${early.count} loads at ${cr(less)} more`, num(early.count), '', '', '', cr(gain), '', '', ''],
    row(`After ${hold} to ${hold * 2} minutes`, waited(hold, hold * 2)),
    row(`After more than ${hold * 2} minutes`, { ...waited(hold * 2), minutes: late.minutes - waited(hold, hold * 2).minutes }),
    span(`This week’s loads, ${hold} minutes apart`, plate.count),
    span(`With ${sent} more ships, ${hold} minutes apart`, more),
    ['Minutes in the week', '', '', '', num(week), '', '', '', ''],
    [`Waiting it takes, ${patience} minutes for each of ${plate.job.ships} ships`, '', '', '', num(waiting), '', '', '', ''],
    [`Left for the other ${late.count}, ${Math.floor((week - early.count * hold) / late.count)} minutes each`, num(late.count), '', '', num(week - early.count * hold), '', '', '', ''],
    ...kept.map(line => kind(`${line.job.name}, ${line.name.toLowerCase()}`, line)),
    kind(`${second.name} without its best load`, { ...unlucky, total: second.total - Math.max(...second.amounts) }),
    ['All sales, Outer run too', num(sales.length), '', '', '', cr(L.kinds.sales), cr(Math.round(tenth(L.kinds.sales))), '', ''],
    ['All jobs, after their costs', '', '', '', '', cr(flying), cr(Math.round(tenth(flying))), '', ''],
  ]

  G.figure('levers', {
    claim: `Right behind another ship, a plate sells for ${cheaper(found)} cr less`,
    rule: ['400', '401'],
    state: { step: 0, limit: hold },
    rest: { step: 3 },
    enter: () => G.walk(2, 3, 2200),
    order: () => ({ does: 'Space out the plate loads', why: `Right behind another ship, plates sell for ${cheaper(found)} cr less.`, gain, each: 'a week', sure: true }),
    pick: { step: (now, value) => [{ set: { limit: hold }, ms: now.limit === hold ? 0 : 300 }, { set: { step: value }, ms: 700 + 1300 * Math.abs(value - now.step), ease: t => t }] },
    tap: { open: (now, id) => { location.hash = `job-${id}` } },
    grab: { limit: (now, { x }, arg, v) => {
      const p = plan(v.w)
      return { limit: clamp(Math.round((x - p.left) / p.minute), least, most) }
    } },
    nudge: { limit: (now, { by }) => ({ limit: clamp(now.limit + by, least, most) }) },
    draw({ step, limit: raw }, v) {
      const p = plan(v.w), seat = seats(p), limit = Math.round(raw), now = split(limit), place = travel(p, seat, step, limit, now)
      const scene = { p, seat, step, limit, now, plated: ours.map(sale => ({ ...sale, spot: place(sale), soon: sale.minutes < limit })) }
      return { h: p.h, body: [ground(scene), dots(scene), G.rule(0, p.base, p.w, p.base, { tone: 'ink', size: 2 }), ...[piles, columns, scale, heads].map(draw => draw(scene))] }
    },
    controls: [{ kind: 'steps', key: 'step', label: 'From a push to an order', names: [`Push all ${percent}%`, 'Which price', 'Why it is weak', 'Space them out'] }],
    say: now => told(now)[1],
    sign: now => told(now)[0],
    table: () => ({ head: ['', 'Sales', 'Average sale', 'A plate', 'Minutes', 'Together', `${percent}% of it`, 'Below average', 'They lack'], rows: [...numbers, ...L.places.open.filter(place => place.price).map((place, i) => [`The ${sent} more ships, buyer ${i + 1}, not counted here`, num(place.plates / plates), cr(place.price * plates), cr(place.price), '', cr(place.paid), '', '', ''])] }),
  })
}
