{
  const { G } = globalThis
  const { h, cr, num, clamp, sum, lantern: L } = G

  const percent = 10
  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job]))
  const raise = amounts => {
    const usual = sum(amounts) / amounts.length
    return { usual: Math.round(usual), trips: amounts.length, poor: amounts.filter(x => x < usual).length, reach: Math.round(sum(amounts, x => Math.max(0, usual - x))) }
  }
  const lines = L.jobs.filter(job => job.trips).flatMap(job => {
    const trips = G.trips(job)
    return G.steps(job).flatMap(({ name, kind, total, leg, place = job.route[leg][0] }, j) => {
      const amounts = trips.map(trip => trip.parts[j]).filter(Boolean)
      return total ? [{ id: `${job.id}-${j}`, job, amounts, name, place, kind, total, moved: Math.abs(total), ...raise(amounts) }] : []
    })
  })
  const [longest, three] = ['moved', 'reach'].map(key => lines.toSorted((a, b) => b[key] - a[key]).slice(0, 3))
  const others = lines.filter(line => !three.includes(line)), named = [...new Set([...longest, ...three])]
  const surprise = three.find(line => !longest.includes(line)), sunk = longest.find(line => !three.includes(line))
  const loads = surprise.amounts.toSorted((a, b) => a - b), unlucky = raise(loads.slice(0, -1))
  const { sales } = L.kinds, flying = sum(L.jobs, job => job.net)
  const [worth, left] = [three, others].map(list => sum(list, line => line.reach))
  L.levers = {
    percent, flying, worth, left, unlucky: unlucky.reach, three: three.map(line => line.id),
    lines: lines.map(({ id, job, name, place, kind, total, usual, trips, poor, reach }) => ({ id, job: job.id, name, place, kind, total, usual, trips, poor, reach })),
  }

  const wrecks = L.jobs.flatMap(job => job.lost.map(loss => ({ moved: loss.value, reach: 0 })))
  const groups = [
    ['flying', 'All jobs', 'More flying', 'ink', [{ moved: flying, reach: 0 }]],
    ['sales', 'Sales', 'Better prices', 'trade'],
    ['fuel', 'Fuel', 'Less fuel', 'ink'],
    ['goods', 'Goods bought', 'Cheaper goods', 'goods'],
    ['ships', 'Ships lost', 'Fewer lost ships', 'short', wrecks],
    ['fees', 'Fees', 'Lower fees', 'soft'],
    ['repairs', 'Repairs', 'Fewer repairs', 'soft'],
  ].map(([kind, book, name, tone, arms = lines.filter(line => line.kind === kind)]) => ({ kind, book, name, tone, arms: arms.toSorted((a, b) => b.moved - a.moved), moved: sum(arms, arm => arm.moved) }))
  const [fly, prices, , , lost] = groups
  const arms = groups.flatMap(group => group.arms.map(arm => ({ arm, group, lit: group === fly ? 'flying' : three.includes(arm) ? 'three' : named.includes(arm) ? 'named' : 'rest' })))
  const heap = arms.map(({ arm }) => arm).filter(arm => others.includes(arm))
  const tints = Object.entries(Object.groupBy(arms, ({ group, lit }) => lit === 'flying' ? lit : group.tone))
  const swings = Object.entries(Object.groupBy(arms, ({ group, lit }) => `${group.tone}-${lit}`))

  const ease = t => t * t * (3 - 2 * t)
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => clamp((t - from) / (to - from), 0, 1)
  const along = (p, centi) => centi / sales * p.long
  const up = (p, centi) => along(p, centi) * 100 / percent

  const tallPlan = w => {
    const from = 40, room = 566
    return {
      tall: true, w, h: from + room + 12, long: Math.min(212, w - 170), from, room, least: 34, value: 0,
      post: 11, thin: 2.4, slit: 1.2, size: 6, text: 15, small: 14, big: 20,
      at: (u, up) => [80 + up, u], pile: { u: from + room - 144, w: 44, gap: 40 },
    }
  }
  const widePlan = (w, long = 356) => {
    const [text, small, big] = w < 720 ? [14, 14, 20] : w < 900 ? [15, 14, 22] : [17, 16, 28]
    const from = 8, y0 = long + 52, thin = long / 93, slit = long / 150, wide = long / 3.4, end = from + long + (prices.arms.length - 1) * (thin + slit)
    const p = {
      tall: false, w, h: y0 + 52, long, from, room: w - 10, least: G.width('lost ships', small, 700), value: G.width('+00,000', text + 1, 800) - 5,
      post: long / 27, thin, slit, size: long / 54, text, small, big,
      at: (u, up) => [u, y0 - up], pile: { u: end + (w - end - wide * 2 - 72) * 0.38, w: wide, gap: 72 },
    }
    return Math.min(spread(p, 0).gap, spread(p, 1).gap) < 12 ? widePlan(w, long - 2) : p
  }
  const plan = v => v.w < 640 ? tallPlan(v.w) : widePlan(v.w)

  const spread = (p, view) => {
    const whole = view === 0, list = whole ? groups : groups.slice(1), wide = whole ? p.post : p.thin, inner = whole ? 0 : p.thin + p.slit
    const spans = list.map((group, i) => Math.max(p.least, along(p, group.moved) + (group.arms.length - 1) * inner + wide, whole && list[i + 1] ? p.value + along(p, group.moved - list[i + 1].moved) : 0))
    return { whole, list, wide, inner, spans, gap: (p.room - sum(spans)) / (list.length - 1) }
  }

  const lay = (p, view, got) => {
    const { whole, list, wide, inner, spans, gap } = spread(p, view), spots = new Map()
    const put = (arm, a, b, u, low, rise) => spots.set(arm, { a, b, low, rise, u, w: wide, base: low, high: rise, cut: 0 })
    if (!whole) put(fly.arms[0], p.from, p.from + along(p, flying), p.from + along(p, flying), 0, 0)
    let start = p.from
    list.forEach((group, i) => {
      let u = start, low = 0
      for (const arm of group.arms) {
        const b = u + along(p, arm.moved), rise = view < 2 ? arm.moved * percent / 100 : arm.reach
        put(arm, u, b, whole ? start + along(p, group.moved) : b, low, rise)
        if (whole) low += rise
        u = b + inner
      }
      start += spans[i] + gap
    })
    return view === 3 ? stack(p, spots, got) : spots
  }

  const stack = (p, spots, got) => {
    const { u, w, gap } = p.pile
    let base = 0
    for (const line of heap) {
      Object.assign(spots.get(line), { rise: 0, u: u + w + gap, w, base, high: line.reach, cut: 1 })
      base += line.reach
    }
    base = 0
    for (const line of three) {
      const high = line.reach * got
      Object.assign(spots.get(line), { rise: high, high, pile: { u, w, base, high, cut: 1.6 } })
      base += high
    }
    return spots
  }

  const turns = (arm, at, a, f) => {
    if (a === 0) return Array(2).fill(ease(clamp(f * 1.4 - at * 0.4, 0, 1)))
    if (a === 1) return Array(2).fill(ease(arm === surprise ? part(f, 0.45, 1) : part(f, 0, 0.55)))
    const wait = 0.06 + 0.58 * Math.max(0, heap.indexOf(arm)) / heap.length
    return [ease(part(f, wait, wait + 0.2)), ease(part(f, wait, wait + 0.34))]
  }
  const move = (a, b, keys, t) => Object.fromEntries(keys.map(k => [k, lerp(a[k], b[k], t)]))
  const armKeys = ['a', 'b', 'low', 'rise'], postKeys = ['u', 'w', 'base', 'high', 'cut']
  const lifted = (spot, by) => ({ ...spot, low: spot.low * by, rise: spot.rise * by, base: spot.base * by, high: spot.high * by })

  const scene = (s, v) => {
    const p = plan(v), a = clamp(Math.floor(s.step), 0, 3), b = Math.min(3, a + 1), f = s.step - a
    const from = lay(p, a, s.got / 100), to = lay(p, b, s.got / 100)
    const now = new Map(arms.map(({ arm }, i) => {
      const one = from.get(arm), two = to.get(arm), [swing, slide] = turns(arm, i / arms.length, a, f)
      return [arm, lifted({ ...move(one, two, armKeys, swing), ...move(one, two, postKeys, slide) }, s.lift)]
    }))
    const piles = three.flatMap((line, i) => {
      const t = a === 3 ? 1 : a === 2 ? ease(part(f, 0.06 + i * 0.14, 0.42 + i * 0.14)) : 0
      return t > 0 ? [{ line, ...move(from.get(line), to.get(line).pile, postKeys, t) }] : []
    })
    return { ...s, p, now, piles, still: f === 0 && s.lift === 1 }
  }

  const point = ([x, y]) => `${x.toFixed(1)} ${y.toFixed(1)}`
  const armPath = (p, { a, b, low, rise }) => `M${point(p.at(a, up(p, low)))}L${point(p.at(b, up(p, low + rise)))}`
  const postPath = (p, { u, w, base, high, cut }) => {
    const low = up(p, base), top = up(p, base + high)
    const [x0, y0] = p.at(u, base ? low + Math.min(cut, (top - low) / 3) : 0), [x1, y1] = p.at(u + w, top)
    return `M${x0.toFixed(1)} ${y0.toFixed(1)}H${x1.toFixed(1)}V${y1.toFixed(1)}H${x0.toFixed(1)}Z`
  }

  const marks = ({ p, now, piles, step }) => {
    const told = part(step, 1, 2), last = 1 - part(step, 2.3, 3), gone = 1 - part(step, 0, 0.4)
    const seen = { three: 1, named: last, rest: (1 - 0.4 * told) * last, flying: gone }
    const thick = lit => lerp(p.size, p.thin, part(step, 0, 1)) * (lit === 'three' || lit === 'named' ? 1 + 0.35 * told : 1)
    const posts = [...tints.map(([k, set]) => [k, set[0].group.tone, set.map(({ arm }) => now.get(arm))]), ['pile', 'trade', piles]]
    return [
      G.shape(posts.flatMap(([, , spots]) => spots.map(spot => postPath(p, { ...spot, cut: 0 }))).join(''), { fill: 'ground', k: 'back' }),
      posts.map(([k, tone, spots]) => G.shape(spots.map(spot => postPath(p, spot)).join(''), { fill: tone, fade: 0.42 * (seen[k] ?? 1), k: `posts-${k}` })),
      G.rule(...p.at(p.tall ? 24 : 0, 0), ...p.at(p.tall ? p.h : p.w, 0), { tone: 'ink', size: 2 }),
      swings.map(([k, set]) => seen[set[0].lit] > 0 && G.shape(set.map(({ arm }) => armPath(p, now.get(arm))).join(''), { line: set[0].group.tone, size: thick(set[0].lit), fade: seen[set[0].lit], k: `arms-${k}` })),
    ]
  }

  const hinges = ({ p, now, step, lift }) => {
    const split = part(step, 0, 1), told = 1 - part(step, 0, 0.3), last = 1 - part(step, 2.3, 3)
    const u = now.get(prices.arms[0]).a, r = p.long * 0.157, turn = Math.atan(lift)
    return [
      arms.map(({ arm, group, lit }) => {
        const first = arm === group.arms[0], held = named.includes(arm)
        const fade = (first ? 1 : part(step, 0.6, 1)) * (held ? 1 : told) * (lit === 'three' ? 1 : last)
        return (first || held) && fade > 0 && G.dot(...p.at(now.get(arm).a, 0), lerp(Math.max(4, p.size * 0.84), Math.max(3, p.thin), split), { fill: 'ground', line: group.tone, size: lerp(3, 2, split), fade })
      }),
      told > 0 && G.group([
        G.shape(`M${point(p.at(u + r, 0))}A${r.toFixed(1)} ${r.toFixed(1)} 0 0 ${p.tall ? 1 : 0} ${point(p.at(u + r * Math.cos(turn), r * Math.sin(turn)))}`, { line: 'ink', size: 2 }),
        G.text(...(p.tall ? p.at(u + r + 24, 7) : p.at(u + r + 7, r * 0.3)), `${percent}%`, { size: p.tall ? p.small : p.text, weight: 700, fade: part(lift, 0.6, 0.9) }),
      ], { fade: told, k: 'tilt' }),
    ]
  }

  const signed = centi => num(centi / 100, { sign: true })
  const under = (p, u, name) => {
    const [x, y] = p.at(u, 0)
    return p.tall ? G.text(x - 12, y + 5, name.replace(/ (?=\S+$)/, '\n'), { size: p.small, weight: 700, at: 'end' }) : G.text(x - 6, y + 26, name.replace(' ', '\n'), { size: p.small, weight: 700 })
  }

  const pushes = ({ p, now, step, lift }) => groups.map(group => {
    const seen = group === fly ? 1 - part(step, 0, 0.3) : group === prices ? 1 : 1 - part(step, 2, 2.3), told = (1 - part(step, 0, 0.25)) * part(lift, 0, 0.2)
    if (seen <= 0) return null
    const { u, w, base, high } = now.get(group.arms.at(-1)), [x, y] = p.at(u + w / 2, up(p, base + high))
    const look = { size: group === fly || group === prices ? p.big : p.text + 1, weight: 800, fade: told }
    return G.group([
      under(p, now.get(group.arms[0]).a, group.name),
      told > 0 && (p.tall ? G.text(x + 10, y, signed(base + high), { ...look, mid: true, halo: true })
        : G.text(group === fly ? 2 : x, y - 12, signed(base + high), { ...look, at: group === fly ? 'start' : 'middle' })),
    ], { fade: seen, k: `push-${group.kind}` })
  })

  const lower = line => line.name.toLowerCase()
  const exact = line => `${line.job.name}, ${lower(line)} ${line.kind === 'fuel' ? 'from' : 'at'} ${line.place}`
  const hint = (p, u0, u1, base, high, tip) => {
    const [x0, y0] = p.at(u0, up(p, base)), [x1, y1] = p.at(u1, up(p, base + high))
    return h`<rect data-tip="${tip}" x="${Math.min(x0, x1)}" y="${Math.min(y0, y1)}" width="${Math.abs(x1 - x0)}" height="${Math.abs(y1 - y0)}" fill="transparent"/>`
  }
  const hints = ({ p, now, piles, step, still }) => {
    if (!still) return null
    if (step === 0) return groups.map(({ arms, name, moved }) => hint(p, now.get(arms[0]).a, now.get(arms[0]).u + p.post, 0, moved * percent / 100, `${name}: ${percent}% of ${num(moved / 100)}`))
    if (step === 3) return [...heap.map(line => ({ line, ...now.get(line) })), ...piles].map(({ line, u, w, base, high }) => hint(p, u, u + w, base, high, `${exact(line)}: ${signed(high)}`))
    return lines.map(line => {
      const { a, b, rise } = now.get(line), more = step === 1 ? `${percent}% of ${num(line.moved / 100)}` : `${signed(rise)} from ${line.poor} of ${G.count(line.trips, 'trip')}`
      return hint(p, a, b + p.thin, 0, Math.max(rise, 200000), `${exact(line)}: ${more}`)
    })
  }

  const full = line => `${line.job.name}${line.job.name.endsWith('s') ? '’' : '’s'} ${lower(line)}`
  const link = (x, y, text, size) => [G.text(x, y, text, { size, weight: 800, halo: true }), G.rule(x, y + 4, x + G.width(text, size, 800), y + 4, { tone: 'trade', size: 2 })]
  const door = (id, ...box) => G.box(...box, { fill: 'transparent', tap: `open:${id}`, label: `Open ${jobs[id].name}` })

  const seat = (p, spots, { a, b, rise }, wide, half, edge) => {
    const [x, y] = p.at(b, up(p, rise)), mid = Math.max(b + p.thin / 2, edge + 8 + half)
    if (p.tall) return { x: x + 10, foot: y + 5, end: x + wide + 17, at: 'start', edge }
    if (b - a > half * 2) return { x: b - 10 - wide, foot: y + Math.min(3, up(p, rise) / (b - a) * 10 - 7), end: b - 10, at: 'end', edge: b + p.thin }
    const crown = Math.max(rise, ...spots.filter(spot => spot.b > mid - half && spot.a < mid + half).map(spot => spot.low + spot.rise))
    return { x: mid - wide / 2, foot: p.at(0, up(p, crown))[1] - 12, end: mid, at: 'middle', edge: mid + half }
  }

  const labels = ({ p, now, step, still }) => {
    let last = 0
    return arms.filter(({ arm }) => named.includes(arm)).map(({ arm: line, lit }) => {
      const seen = part(step, 0.65, 1) * (lit === 'three' ? 1 : 1 - part(step, 2, 2.25)), loud = line === surprise ? 1 - Math.abs(clamp(step, 1, 3) - 2) : 0
      if (seen <= 0) return null
      const name = p.w < 1080 ? line.name : full(line), value = signed(now.get(line).rise), size = lerp(p.text, p.big, loud), weight = lerp(600, 800, loud)
      const wide = G.width(name, p.text, 800), { x, foot, end, at, edge } = seat(p, [...now.values()], now.get(line), wide, Math.max(wide, G.width(value, size, weight)) / 2, last)
      const top = p.tall ? foot : foot - 6 - size * 1.08
      last = edge
      return G.group([
        link(x, top, name, p.text), G.text(end, foot, value, { size, weight, at, halo: true }),
        still && door(line.job.id, x - 6, top - p.text - 4, wide + (p.tall ? 82 : 12), foot - top + p.text + 11),
      ], { fade: seen, k: `line-${line.id}` })
    })
  }

  const guarded = ({ p, now, step, still }) => {
    const seen = 1 - part(Math.abs(step - 2), 0, 0.22)
    if (seen <= 0) return null
    const [x0, y0] = p.at(now.get(lost.arms[0]).a, 0), [x, y] = p.tall ? [x0 + 10, y0 + 16] : [x0 - 4, y0 - 18]
    return G.group([link(x, y, 'See Guard', p.text), still && door('guard', x - 6, y - 18, G.width('See Guard', p.text, 800) + 12, 28)], { fade: seen, k: 'guarded' })
  }

  const week = ({ p }) => {
    const level = up(p, L.result), [x, y] = p.at(p.tall ? p.h : p.w, level), said = `This week ${signed(L.result)}`
    return G.group([
      G.rule(...p.at(p.tall ? 26 : 0, level), x, y, { tone: 'ink', size: 1.5, dash: '2 5' }),
      p.tall ? G.text(x, 18, said, { size: p.small, weight: 700, at: 'middle' }) : G.text(x, y - 9, said, { size: p.text, weight: 700, at: 'end' }),
    ], { k: 'week' })
  }

  const totals = ({ p, piles, step, got }) => {
    const seen = part(step, 2.75, 3), { u, w, gap } = p.pile, mine = worth * got / 100, level = up(p, mine)
    if (seen <= 0) return null
    const pile = (at, centi, name, size) => {
      const [x, y] = p.at(at + w / 2, up(p, centi)), [x0, y0] = p.at(at + w / 2, 0)
      return p.tall ? [
        G.text(x0 + 4, y0 - w / 2 - 9, name, { size: p.text, weight: 700, halo: true }), G.text(x0 + 11 + G.width(name, p.text, 700), y0 - w / 2 - 9, signed(centi), { size, weight: 800, halo: true }),
      ] : [G.text(x, y - 12, signed(centi), { size, weight: 800, at: 'middle', halo: true }), G.text(x0, y0 + 26, name, { size: p.small, weight: 700, at: 'middle' })]
    }
    const inside = ({ line, base, high }) => {
      const long = up(p, high)
      return (p.tall || long > 24) && G.text(...p.at(u + w / 2, up(p, base) + long / 2), line.name, { size: p.small, weight: 700, at: 'middle', mid: true, room: (p.tall ? long : w) - 8 })
    }
    return [
      G.group([
        !p.tall && G.rule(...p.at(u, level), ...p.at(u + w + gap, level), { tone: 'ink', size: 2 }),
        pile(u, mine, 'These three', p.big), pile(u + w + gap, left, `The other ${others.length}`, p.text), piles.map(inside),
      ], { fade: seen, k: 'totals' }),
      G.group(G.knob(...p.at(u + (p.tall ? w / 2 : w + gap / 2), level), { way: p.tall ? 'h' : 'v', r: 16, grab: 'got', label: 'How much of it works', said: `${got} percent`, now: got, low: 10, high: 100 }), { fade: seen, k: 'handle' }),
    ]
  }

  const share = line => `${Math.round(line.reach / line.moved * 100)}%`
  const floors = three.map((line, i) => `${lower(line)} ${num(line.usual / 100)}${i ? '' : ' a trip'}`).join(', ')
  const partly = got => `If only ${got}% of this works out, the week still grows by ${Math.round(worth * got / L.result)}%. To double the week, ${Math.ceil(L.result / worth * 100)}% has to work out.`
  const tenth = list => sum(list, line => line.moved) * percent / 100
  const scenes = [
    () => ['funded', 'Push the prices', sales * percent / 100, 'Estimate. More flying raises every cost.',
      `Each arm is as long as the money behind it. Lift all by the same ${percent}% and the longest rises highest.`],
    () => ['unknown', 'Push the longest?', tenth(longest), `Estimate, if all three could move ${percent}%.`,
      `The same ${percent}% again, on each of the ${lines.length} lines in the jobs. The longest look best: ${G.list(longest.map(lower))}.`],
    () => ['funded', `Look at the ${lower(surprise)}`, surprise.reach, `Estimate. ${num(unlucky.reach / 100)} without its best load.`,
      `Lift each weak trip to its line’s average. ${sunk.name} moves ${share(sunk)}, ${lower(surprise)} ${share(surprise)}: more than all of ${surprise.job.name} earned.`],
    got => ['funded', 'Lift three prices', worth * got / 100, `Projected week ${num((L.result + worth * got / 100) / 100)}, if buyers pay.`,
      got === 100 ? `These three match the other ${others.length}. Hold out for their averages: ${floors}.` : partly(got)],
  ]
  const told = s => scenes[Math.round(s.step)](s.got)

  G.figure('levers', {
    claim: `Better prices beat more flying, ${Math.round(sales / flying)} to 1`,
    rule: ['400', '401'],
    state: { step: 0, lift: 1, got: 100 },
    rest: { step: 3 },
    enter: () => G.walk(2, 3, 2200),
    order: () => ({ does: 'Hold out for three prices', why: 'Weak sales of plate, scrap and rooms drag the week down.', gain: worth, each: 'a week, if buyers pay', sure: false }),
    pick: { step: (now, value) => ({ set: { step: value, lift: 1, got: 100 }, ms: 800 + 1200 * Math.abs(value - now.step), ease: t => t }) },
    tap: { open: (now, id) => { location.hash = `job-${id}` } },
    draw(s, v) {
      const c = scene(s, v)
      return { h: c.p.h, body: [week, marks, hinges, hints, pushes, guarded, labels, totals].map(draw => draw(c)) }
    },
    grab: { got: (now, { x, y }, arg, v) => {
      const p = plan(v), [x0, y0] = p.at(0, 0)
      return { got: clamp(Math.round((p.tall ? x - x0 : y0 - y) / up(p, worth) * 100), 10, 100) }
    } },
    nudge: { got: (now, { by }) => ({ got: clamp(now.got + by * 5, 10, 100) }) },
    controls: [{ kind: 'steps', key: 'step', label: 'From one push to a plan', names: [`Push all ${percent}%`, 'Line by line', 'How far each goes', 'Push these three'] }],
    say: s => told(s).at(-1),
    sign: s => {
      const [state, word, figure, note] = told(s)
      return { state, word, figure: cr(G.snap(figure, 100), { sign: true }), note }
    },
    chip: () => ({ state: 'funded', figure: signed(worth), word: 'waits in three prices' }),
    table: () => ({
      head: ['', 'This week', `Pushed ${percent}%`, 'Trips', 'Below average', 'Average', 'Raised to average'],
      rows: [
        ...groups.map(group => [group.book, cr(L.kinds[group.kind] ?? flying), cr(group.moved * percent / 100), '', '', '', group === fly || group === lost ? '' : cr(sum(group.arms, line => line.reach))]),
        ['Unexplained', cr(-L.unexplained), '', '', '', '', ''],
        ['Result', cr(L.result), '', '', '', '', ''],
        ...lines.map(line => [exact(line), cr(line.total), cr(tenth([line])), num(line.trips), num(line.poor), cr(line.usual), cr(line.reach)]),
        [`${surprise.name} without its best load`, cr(surprise.total - loads.at(-1)), '', num(unlucky.trips), num(unlucky.poor), cr(unlucky.usual), cr(unlucky.reach)],
        ...[['The three longest', longest], ['These three', three], [`The other ${others.length}`, others]].map(([name, list]) => [name, '', cr(tenth(list)), '', '', '', cr(sum(list, line => line.reach))]),
        ['Projected week with these three', cr(L.result + worth), '', '', '', '', ''],
      ],
    }),
  })
}
