{
  const { G } = globalThis
  const { cr, num, clamp, sum, range, lantern: L } = G

  const jobs = Object.fromEntries(L.jobs.map(job => [job.id, job])), { before } = L
  const whole = centi => G.snap(centi, 100)
  const signed = centi => cr(whole(centi), { sign: true })
  const brief = centi => num(centi / 100, { sign: true })
  const plain = centi => num(Math.abs(centi) / 100)

  const last = L.wallet.laps.at(-2), now = L.result
  const trips = Object.fromEntries(L.jobs.map(job => [job.id, G.trips(job)])), ended = list => sum(list, trip => trip.end)
  const load = 10, sold = jobs.exchange.trips * load, plate = G.steps(jobs.exchange).find(step => step.name === 'Plate').total / sold, dearer = plate - before.plate
  const orders = L.monday.map(({ job: id, ships, each }) => {
    const { name, ships: all } = jobs[id], flown = trips[id].filter(trip => trip.i % all >= all - ships), gone = flown.filter(trip => trip.lost).length
    const came = ended(flown) - (id === 'exchange' ? flown.length * load * dearer : 0)
    return { id, name: [name], ships, gone, flown: flown.length, each, promise: ships * each, came, real: came / ships, page: `job-${id}` }
  })
  const best = Math.max(...trips.salvage.map(trip => trip.end))
  const lost = L.jobs.flatMap(job => job.lost).length, wrecks = -L.kinds.ships, earlier = sum(Object.values(before.jobs), job => job.wrecks)
  const luck = [
    { id: 'price', name: ['Plate price', 'Plates'], note: [`${num(before.plate / 100)} to ${num(plate / 100)} cr`, `${brief(dearer)} cr each`], was: sold * before.plate, is: sold * plate },
    { id: 'wreck', name: ['One wreck', 'Wreck'], note: ['by Salvage'], was: 0, is: best },
    { id: 'lost', name: ['Ships lost'], note: ['one more', 'one more'], was: -earlier, is: -wrecks },
  ].map(one => ({ ...one, came: one.is - one.was }))
  const old = Object.entries(before.jobs).map(([id, { ships, net, wrecks: sunk }]) => {
    const order = orders.find(one => one.id === id), mine = order ? order.came : 0
    const is = jobs[id].net + jobs[id].wrecks - mine - (id === 'exchange' ? sold * dearer : 0) - (id === 'salvage' ? best : 0)
    return { id, name: jobs[id].name, ships, was: net + sunk, is }
  })
  const rest = { id: 'rest', name: ['Other trips', 'Others'], note: ['no order, no luck', 'as before'], was: sum(old, one => one.was), is: sum(old, one => one.is) }
  rest.came = rest.is - rest.was
  const gap = { id: 'gap', name: ['Unexplained', 'Missing'], note: [], came: before.unexplained - L.unexplained }

  const items = [...orders, ...luck, rest, gap], total = list => sum(list, one => one.came)
  const promised = sum(orders, order => order.promise), ours = total(orders), chance = total(luck), more = now - last
  const failed = orders.filter(order => order.came < 0), good = orders.filter(order => order.came >= 0), [bad] = failed, least = good.toSorted((a, b) => a.came - b.came)[0]
  const levels = items.reduce((sums, one) => [...sums, sums.at(-1) + one.came], [last])
  const dream = orders.reduce((sums, one) => [...sums, sums.at(-1) + one.promise], [last])
  const roof = Math.max(...levels, ...dream, ...orders.map((order, i) => levels[i] + order.promise))

  const ease = t => t * t * (3 - 2 * t)
  const lerp = (a, b, t) => a + (b - a) * t
  const part = (t, from, to) => ease(clamp((t - from) / (to - from), 0, 1))
  const groups = [[1, orders.length], [orders.length + 1, orders.length + luck.length]], end = items.length + 1

  const plan = v => {
    if (v.w < 700) {
      const row = 62, thick = 22, head = 32, k = (v.w - 6) / roof
      const top = i => 4 + i * row + groups.filter(([from]) => i >= from).length * head + (i > groups[1][1] ? 12 : 0)
      return { tall: true, w: v.w, k, thick, top, size: 16, h: top(end) + row - 8, at: (i, money) => [3 + money * k, top(i) + 26] }
    }
    const columns = end + 1, gap = v.w * 0.026, wide = (v.w - gap * (columns - 1)) / columns, high = v.wide ? 262 : 236, k = high / roof, ground = 74 + high
    return { w: v.w, k, wide, gap, pitch: wide + gap, ground, size: v.w >= 980 ? 16 : 14, h: ground + 78, at: (i, money) => [i * (wide + gap), ground - money * k] }
  }
  const place = (p, i, from, to, grow = 0) => {
    const [low, high] = [Math.min(from, to), Math.max(from, to)], long = Math.max((high - low) * p.k, 2), [x, y] = p.at(i, p.tall ? low : high)
    return p.tall ? [x, y - grow, long, p.thick + grow * 2] : [x - grow, y, p.wide + grow * 2, long]
  }
  const slab = (p, i, from, to, look) => G.box(...place(p, i, from, to), look)
  const promise = (p, i, from, to, fade) => {
    const [x, y, w, h] = place(p, i, from, to, 3)
    return G.group([G.box(x, y, w, h, { fill: 'none', line: 'ground', size: 6 }), G.box(x, y, w, h, { fill: 'none', line: 'trade', size: 2.25 })], { fade })
  }

  const wordsOf = (p, { name, short = [], notes = [], value }) => {
    const own = G.width(name[0], p.size, 800), right = G.width(value, p.size, 700), note = G.fit([...notes, ...short], p.w - own - right - 24, 15)
    return { own, right, note, reach: own + (note ? 9 + G.width(note, 15) : 0) }
  }
  const caption = (p, i, { name, notes = [], lines = [], value, level, up = true, tone = 'ink', fade = 1 }) => {
    if (p.tall) {
      const y = p.top(i) + 14, { own, note } = wordsOf(p, { name, notes, value })
      return [
        G.text(0, y, name[0], { size: p.size, weight: 800 }),
        note && G.text(own + 9, y, note, { size: 15, tone: 'soft' }),
        G.text(p.w, y, value, { size: p.size, weight: 700, at: 'end', tone, fade }),
      ]
    }
    const x = p.at(i, 0)[0], middle = x + p.wide / 2, y = p.at(i, level)[1], room = p.pitch - 4, words = G.fit(name, room, p.size, 800) ?? name.at(-1)
    const side = G.width(words, p.size, 800) <= p.wide ? 'middle' : i === 0 ? 'start' : i === end ? 'end' : 'middle'
    return [
      G.text({ start: x, middle, end: x + p.wide }[side], p.ground + 22, words, { size: p.size, weight: 800, at: side }),
      lines.map((line, n) => G.text(middle, p.ground + 22 + (n + 1) * p.size * 1.28, line, { size: p.size - 1, tone: 'soft', at: 'middle', room })),
      G.text(G.clamp(middle, G.width(value, p.size + 1, 800) / 2, p.w - G.width(value, p.size + 1, 800) / 2), up ? y - 9 : y + p.size + 5, value, { size: p.size + 1, weight: 800, at: 'middle', tone, fade }),
    ]
  }
  const captions = {
    first: { name: ['Week before', 'Before'], value: cr(whole(last)) },
    last: { name: ['This week'], value: cr(whole(now)) },
    ...Object.fromEntries(orders.map(({ id, name, ships, promise: hoped, came }) => [id, { name, value: brief(came), notes: [`+${ships} ships, promised ${plain(hoped)}`, `promised ${plain(hoped)}`], lines: [[`+${ships} ships`], [`promised ${plain(hoped)}`, `of ${plain(hoped)}`]] }])),
    ...Object.fromEntries([...luck, rest, gap].map(({ id, name, note, came }) => [id, { name, value: brief(came), notes: note, lines: note.length ? [note] : [] }])),
  }

  const weeks = (p, s) => [[0, 'first', last], [end, 'last', now]].map(([i, id, money]) => G.group([
    slab(p, i, 0, money * part(s.step, -1, 0), { fill: 'ink' }),
    caption(p, i, { ...captions[id], value: p.tall || p.size > 14 ? captions[id].value : num(money / 100), level: money }),
  ], { k: `week-${i}` }))

  const shown = (s, i, from) => part(s.step, from + i * 0.24, from + 0.3 + i * 0.24)
  const given = (p, s) => orders.map((order, i) => {
    const seen = shown(s, i, 0.1), came = shown(s, i, 1.1), moved = i ? shown(s, i - 1, 1.1) : 1
    if (!seen) return null
    const from = lerp(dream[i], levels[i], moved), low = order.came < 0
    return G.group([
      came > 0 && slab(p, i + 1, from, from + order.came * came, { fill: low ? 'short' : 'trade' }),
      promise(p, i + 1, from, from + order.promise * seen),
      caption(p, i + 1, { ...captions[order.id], level: low ? from + order.came : from + Math.max(order.promise, order.came), up: !low, tone: low ? 'short' : 'ink', fade: came }),
    ], { fade: seen, k: `order-${order.id}` })
  })
  const nobody = (p, s) => [...luck, rest, gap].map((one, n) => {
    const i = orders.length + n, grown = shown(s, n * 0.6, 2.12), from = levels[i], low = one.came < 0
    if (!grown) return null
    return G.group([
      slab(p, i + 1, from, from + one.came * grown, one === gap ? { fill: 'none', line: 'ink', size: 2, dash: '5 4' } : { fill: 'soft' }),
      caption(p, i + 1, { ...captions[one.id], level: from + one.came, up: !low, tone: one.id === 'lost' ? 'short' : 'ink' }),
    ], { fade: Math.min(1, grown * 2), k: `luck-${one.id}` })
  })

  const heading = (p, s, group) => group ? { text: `Good and bad luck ${signed(chance)}`, fade: part(s.step, 2.6, 2.9) }
    : { text: s.step < 1.5 ? G.fit([`${G.capital(G.word(orders.length))} orders promised ${signed(promised)}`, `Promised ${signed(promised)}`], p.w, 18, 800) : G.fit([`Our orders ${signed(ours)}`, `Orders ${signed(ours)}`], p.w - 104, 18, 800), fade: part(s.step, 0.6, 0.9) * (1 - 2 * Math.max(0, 0.5 - Math.abs(s.step - 1.5))) }
  const heads = (p, s) => groups.map(([from, to], i) => {
    const { text, fade } = heading(p, s, i)
    return p.tall ? G.text(0, p.top(from) - 13, text, { size: 18, weight: 800, fade }) : G.group([G.span(p.at(from, 0)[0], p.at(to, 0)[0] + p.wide, 34, { label: text, size: p.size + 3, weight: 800, tick: 8 })], { fade })
  })
  const legend = (p, s) => {
    const fade = p.tall ? part(s.step, 1.6, 1.9) : part(s.step, 0.6, 0.9), y = p.tall ? p.top(1) - 24 : 58, wide = G.width('promised', 15, 600), x = p.tall ? p.w - wide - 24 : 1.5
    return G.group([G.box(x, y, 15, 13, { fill: 'none', line: 'trade', size: 2.25 }), G.text(x + 24, y + 12, 'promised', { size: 15, weight: 600 })], { fade, k: 'legend' })
  }

  const threads = (p, s) => range(end).map(i => {
    const level = i < dream.length ? lerp(dream[i], levels[i], i ? shown(s, i - 1, 1.1) : 1) : levels[i]
    const fade = i === end - 1 ? part(s.step, 2.8, 3) : i < orders.length ? shown(s, i, 0.1) : shown(s, (i - orders.length) * 0.6, 2.12)
    if (!fade) return null
    const look = { tone: 'ink', size: 1.5, dash: '2 4', fade }, [x, y] = p.at(i, level)
    if (!p.tall) return G.rule(x + p.wide + 3, y, p.at(i + 1, level)[0] - 3, y, look)
    const next = p.at(i + 1, 0)[1], id = i === end - 1 ? 'last' : items[i].id, { reach, right } = wordsOf(p, captions[id]), group = groups.findIndex(([from]) => from === i + 1)
    const blocked = x < reach + 7 || x > p.w - right - 7 || group >= 0 && (x < G.width(heading(p, s, group).text, 18, 800) + 7 || group === 0 && s.step > 1.5 && x > p.w - 100)
    return blocked ? [G.rule(x, y + p.thick, x, y + p.thick + 7, look), G.rule(x, next - 6, x, next, look)] : G.rule(x, y + p.thick, x, next, look)
  })

  const better = (p, s) => {
    const fade = 1 - part(s.step, 0, 0.25)
    if (!fade) return null
    if (p.tall) {
      const from = [p.at(0, last)[0], p.top(0) + 54], to = [p.at(end, now)[0], p.top(end) - 6]
      return G.group([G.arrow([from, to], { tone: 'build', size: 4 }), G.text(0, (from[1] + to[1]) / 2, signed(more), { size: 27, weight: 800, tone: 'build', halo: true })], { fade, k: 'better' })
    }
    const [x0, y0] = p.at(0, last), [x1, y1] = p.at(end, now), from = [x0 + p.wide + 14, y0], to = [x1 - 14, y1]
    return G.group([
      G.arrow([from, to], { tone: 'build', size: 4 }),
      G.text((from[0] + to[0]) / 2, (y0 + y1) / 2 - 26, signed(more), { size: p.w > 900 ? 52 : 38, weight: 800, at: 'middle', tone: 'build' }),
    ], { fade, k: 'better' })
  }

  const bars = [{ id: 'first', name: ['Week before'], came: last }, ...items, { id: 'last', name: ['This week'], came: now }]
  const spots = (p, s) => bars.map((one, i) => {
    if (s.step % 1 || s.step > 3 || !(i === 0 || i === end || (i <= orders.length ? s.step >= 1 : s.step >= 3))) return null
    const [x, y] = p.tall ? [0, p.top(i) - 2] : [p.at(i, 0)[0] - p.gap / 2, 50]
    return G.box(x, y, p.tall ? p.w : p.pitch, p.tall ? 54 : p.h - 50, { fill: 'transparent', tap: `look:${one.id}`, on: s.look === one.id, label: `${one.name[0]}, ${signed(one.came)}` })
  })

  const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
  const marks = () => {
    const { job, landings, today, make } = L, [first, second] = L.room, spaced = landings.late.usual / landings.plates
    const daily = sum(today.promises.filter(one => one.day > 0), one => one.day), late = today.tanker - today.trip / daily * 24
    const { good, units } = make.order, craft = make.crafts.find(one => one.makes === good), pay = make.goods[good].price
    const own = (craft.fee + sum(Object.entries(craft.takes), ([part, n]) => n * make.goods[part].price)) / craft.gives
    const new24 = ({ job: id, ships, each }, floor) => ({ name: jobs[id].name, note: `${ships} more ships`, see: [`${cr(each)} a ship`], stop: [`under ${cr(floor)} a ship`, `under ${cr(floor)}`] })
    return [
      { name: G.list(L.close.map(id => jobs[id].name)), note: 'closed today', see: ['no ship on either', 'no ship'], stop: [`only ${job.needed - 1} of ${job.places} new places found`, `only ${job.needed - 1} new places`] },
      new24(first, second.each), new24(second, 0),
      { name: 'Plates', note: `sold ${landings.limit} minutes apart`, see: [`${cr(Math.round(spaced))} each`], stop: [`under ${cr(Math.round(plate))} each`, `under ${cr(Math.round(plate))}`] },
      { name: 'Fuel', note: 'to Borealis', see: [`there tonight at ${(today.fetched + 8) % 24}:00`, `tonight, ${(today.fetched + 8) % 24}:00`], stop: [`not there by ${days[Math.floor((late + 8) / 24)]}`] },
      { name: G.capital(make.goods[good].many ?? `${good}s`), note: `${units} to buy`, see: [`${cr(pay)} each`], stop: [`over ${cr(Math.round(own))} each`, `over ${cr(Math.round(own))}`] },
    ]
  }
  const monday = (p, s) => {
    const seen = part(s.step, 3.35, 3.7)
    if (!seen) return null
    const rows = marks(), { w } = p, size = w >= 980 ? 17 : 16
    const drawn = (i, x0, x1, y, one, words) => {
      const grown = part(s.step, 3.4 + i * 0.06, 3.7 + i * 0.06)
      return G.group([G.rule(x0, y, lerp(x0, x1, grown), y, { tone: 'rule', size: 5 }), G.gate(x0, y, { tone: 'short', long: 22 }), G.stop(lerp(x0, x1, grown), y, { r: 8, tone: 'trade', size: 4 }), words], { fade: grown, k: `mark-${i}` })
    }
    if (p.tall) return G.group([
      G.text(0, 18, 'Call it back', { size: 16, weight: 800, tone: 'short' }), G.text(w, 18, 'What you should see', { size: 16, weight: 800, at: 'end' }),
      rows.map((one, i) => {
        const y = 58 + i * 96, wide = G.width(one.name, 17, 800), see = G.fit(one.see, w * 0.5, 15, 700)
        return drawn(i, 6, w - 12, y + 18, one, [
          G.text(0, y, one.name, { size: 17, weight: 800 }), G.text(wide + 9, y, [one.note], { size: 15, tone: 'soft', room: w - wide - 9 }),
          G.text(0, y + 48, one.stop, { size: 15, weight: 600, room: w - G.width(see, 15, 700) - 14 }), G.text(w, y + 48, see, { size: 15, weight: 700, at: 'end' }),
        ])
      }),
    ], { fade: seen, k: 'monday' })
    const pitch = (p.h - 56) / rows.length, a = w * 0.5, b = w * 0.74
    return G.group([
      G.text(a - 18, 20, 'Call it back', { size, weight: 800, tone: 'short', at: 'end' }), G.text(b + 22, 20, 'What you should see', { size, weight: 800 }),
      rows.map((one, i) => {
        const y = 56 + i * pitch
        return G.group([
          i > 0 && G.rule(0, y - pitch / 2, w, y - pitch / 2, { tone: 'rule', size: 1 }),
          drawn(i, a, b, y, one, [
            G.text(0, y - 3, one.name, { size: size + 1, weight: 800 }), G.text(0, y + 17, one.note, { size: size - 2, tone: 'soft' }),
            G.text(a - 18, y, one.stop, { size, weight: 600, at: 'end', mid: true, room: w * 0.27 }), G.text(b + 22, y, one.see, { size, weight: 700, mid: true, room: w - b - 22 }),
          ]),
        ])
      }),
    ], { fade: seen, k: 'monday' })
  }

  const verdict = one => one.came >= one.promise ? 'and brought more' : one.came >= one.promise * 0.9 ? 'and brought nearly all of it' : one.came >= 0 ? 'and brought less' : 'and did the opposite'
  const idle = L.ships - sum(old, one => one.ships), wrecked = L.jobs.flatMap(job => job.lost).length - 1
  const weekOf = one => one.id === 'first' ? { state: 'unknown', brief: `Week before, ${idle} ships idle`, figure: cr(whole(last)), note: 'Before last Monday’s orders.', say: `${idle} ships had no job then, plates sold at ${cr(before.plate)} and ${G.word(wrecked)} ships were lost.` }
    : { state: 'unknown', brief: `This week, ${jobs.idle.ships} ships idle`, figure: cr(whole(now)), note: `${signed(more)} on the week before.`, open: ['', 'See every job'], say: `${jobs.idle.ships} ships have no job now, plates sold at ${cr(Math.round(plate))} and ${G.word(wrecked + 1)} ships were lost.` }
  const reason = one => {
    if (one.id === 'price') return { brief: 'Luck, plates sold dearer', note: `${num(sold)} plates at ${cr(Math.round(plate))}, after ${cr(before.plate)}.`, open: ['levers', 'What moves the price?'], say: 'Buyers bid more this week, and next week they can bid less. New ships are counted at the old price, so no order gets credit for this.' }
    if (one.id === 'wreck') return { brief: 'Luck, one rich wreck', note: `One rich find among ${jobs.salvage.trips} trips.`, open: ['job-salvage', 'See the trip'], say: 'Nobody can order the next one.' }
    if (one.id === 'lost') return { brief: 'Luck, one more ship lost', note: `${G.capital(G.word(lost))} ships, one more than the week before.`, open: ['ship', 'What they cost'], say: `${G.capital(G.word(bad.gone))} of them were new on ${bad.name[0]}. They count here and not in the order, which lost money even without them.` }
    if (one === rest) return { brief: 'Trips no order changed', note: 'Trips that no order changed.', say: 'Some jobs earned a little more than the week before, some a little less.' }
    if (one === gap) return { brief: 'Nobody can explain it', note: 'No job owns up to it.', open: ['trust', 'How it was searched'], say: least.came > -gap.came ? `Even if all of it was missing from ${least.name[0]}, that order would still be ahead.` : `It could change what we say about ${least.name[0]}.` }
    return {
      brief: `Promised ${plain(one.promise)}, brought`, note: `Promised ${brief(one.promise)}, ${verdict(one)}.`, open: [one.page, `Open ${one.name[0]}`],
      say: `Its ${one.ships} new ships flew ${one.flown} trips. Each ship was to bring ${cr(whole(one.each))} and ${one.real < 0 ? `lost about ${cr(whole(-one.real))}, lost ships not counted` : `brought about ${cr(whole(one.real))}${one.id === 'exchange' ? ' at the old plate price' : ''}`}.`,
    }
  }
  const [low, high] = [-luck.at(-1).came, sum(luck.slice(0, -1), one => one.came)]
  const over = good.filter(one => one.came >= one.promise).map(one => one.name[0]), near = good.filter(one => one.came < one.promise && one.came >= one.promise * 0.9).map(one => one.name[0])
  const scenes = [
    { sign: { state: 'unknown', word: 'Was that us?', figure: signed(more), note: 'Better than the week before.' }, say: `The week before ended at ${cr(whole(last))}, this week at ${cr(whole(now))}. A better week does not prove that the orders were good.` },
    { sign: { state: 'unknown', word: 'Promised', figure: signed(promised), note: 'Written down before the ships left.' }, say: `Last Monday ${sum(orders, order => order.ships)} idle ships got work on ${G.word(orders.length)} jobs. Each order said what it should bring, so now it can be checked.` },
    { sign: { state: 'short', word: bad.name[0], figure: signed(bad.came), note: `It was to bring ${signed(bad.promise)}.`, open: [bad.page, 'What went wrong?'] }, say: `${G.list(over)} brought more than promised${near.length ? `, ${G.list(near)} nearly all of it` : ''}. Each new ${bad.name[0]} ship lost about ${cr(whole(-bad.real))}, and the ships that never came back are not even counted.` },
    { sign: { state: 'holds', word: `${G.capital(G.word(good.length))} of ${G.word(orders.length)} worked`, figure: signed(ours), note: `${bad.name[0]} ate ${cr(whole(-bad.came))} of what the others made.`, open: [bad.page, 'Close it'] }, say: `Good and bad luck nearly cancel out: plates and a wreck brought ${plain(high)}, one more lost ship took ${plain(low)}. So the better week is our own work.` },
    { sign: { state: 'holds', word: 'Write these down', note: 'What to see on each job, and where to stop.' }, say: 'Every order gets two numbers before the ships leave: what you should see next Monday, and where you call it back. Anything between the two gets one more week.' },
  ]
  const told = s => {
    const one = s.look && s.step <= 3 && bars.find(bar => bar.id === s.look)
    if (!one) return scenes[Math.round(s.step)]
    if (!items.includes(one)) {
      const { say, ...sign } = weekOf(one)
      return { sign: { word: one.name[0], ...sign }, say }
    }
    const { note, open, say, ...more } = reason(one)
    return { sign: { state: one === gap ? 'unknown' : one.came < 0 ? 'short' : 'funded', word: one.name[0], figure: signed(one.came), note, open, ...more }, say }
  }

  G.figure('worked', {
    claim: `${G.capital(G.word(good.length))} orders worked, ${bad.name[0]} did not`,
    rule: ['1007', '1003', '504', '402', '600'],
    chip: () => ({ state: 'holds', figure: signed(ours), word: `${G.word(good.length)} worked, ${G.word(failed.length)} did not` }),
    state: { step: 0, look: '' },
    rest: { step: 3, look: '' },
    enter: () => G.walk(0, 3, 4200),
    pick: { step: (now, value) => ({ set: { step: value, look: '' }, ms: 500 + 900 * Math.abs(value - now.step), ease: t => t }) },
    tap: { look: (now, id) => ({ set: { look: now.look === id ? '' : id }, ms: 160 }) },
    topic: s => s.look && 'What came of it?',
    draw(s, v) {
      const p = plan(v), fade = 1 - part(s.step, 3, 3.3)
      return {
        h: p.h,
        body: [
          fade > 0 && G.group([
            !p.tall && G.rule(0, p.ground, p.w, p.ground, { tone: 'ink', size: 2 }),
            threads(p, s), weeks(p, s), given(p, s), nobody(p, s), !G.bare && [heads(p, s), legend(p, s)], better(p, s), spots(p, s),
          ], { fade: fade < 1 ? fade : null, k: 'bridge' }),
          monday(p, s),
        ],
      }
    },
    controls: [{ kind: 'steps', key: 'step', label: 'From a better week to next Monday', names: ['A better week', 'What we promised', 'What came of it', 'Good and bad luck', 'Next Monday'] }],
    say: s => told(s).say,
    sign: s => told(s).sign,
    table: () => {
      const three = (was, is) => [signed(was), signed(is), signed(is - was)]
      return {
        head: ['', 'Promised, or before', 'Came, or now', 'Difference'],
        rows: [
          ['Week before', '', cr(whole(last)), ''],
          ...orders.map(order => [`${order.name[0]}, the ${order.flown} trips of its ${order.ships} new ships${order.id === 'exchange' ? ', plates at the old price' : order.gone ? `, ${G.word(order.gone)} lost ships left out` : ''}`, ...three(order.promise, order.came)]),
          [`Plate price, ${num(sold)} plates`, ...three(luck[0].was, luck[0].is)], ['One wreck of Salvage', ...three(luck[1].was, luck[1].is)], ['Ships lost, all jobs', ...three(luck[2].was, luck[2].is)],
          ...old.filter(one => one.was || one.is).map(one => [`${one.name}, the ${one.ships} ships it had before`, ...three(one.was, one.is)]),
          ['Unexplained', ...three(-before.unexplained, -L.unexplained)],
          ['This week', '', cr(whole(now)), ''],
        ],
      }
    },
  })
}
