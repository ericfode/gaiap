{
  const { G } = globalThis
  const { count, num, clamp, mix, range, word } = G
  const slots = 8, fewest = 4

  const day = [
    { name: '7 at dawn' },
    { name: '2 used', from: 'tank', to: 'gone', n: 2, told: 'used' },
    { name: '3 bought', from: 'sellers', to: 'tank', n: 3, told: 'bought' },
    { name: '2 sent', from: 'tank', to: 'ship', n: 2, told: 'sent by ship' },
    { name: '1 made', from: 'works', to: 'tank', n: 1, told: 'made' },
    { name: '1 spilled', from: 'tank', to: 'gone', n: 1, told: 'spilled' },
    { name: 'Count' },
  ]
  const last = day.length - 1
  const change = (event, place) => event.to === place ? event.n : event.from === place ? -event.n : 0
  const yards = day.reduce((all, event) => {
    const yard = all.at(-1) ?? { tank: 7, ship: 0, gone: 0 }
    return [...all, Object.fromEntries(Object.entries(yard).map(([place, x]) => [place, x + change(event, place)]))]
  }, [])
  const books = yards[last].tank
  const ours = yard => yard.tank + yard.ship
  const signed = n => num(n, { sign: true })

  const frame = ({ w }) => {
    const roomy = w >= 860
    const left = roomy ? 150 : 14
    const inner = w - (roomy ? 128 : w < 620 ? 40 : 96), outer = w - (w < 620 ? 9 : 36)
    const pitch = (inner - left - (roomy ? 150 : 22)) / slots
    const high = clamp(pitch * 0.55, 30, 46), wheel = high / 7, lift = high + wheel * 1.55
    const tank = (roomy ? 66 : 74) + lift
    const ship = tank + (roomy ? 80 : 102) + lift
    const zone = ship + (roomy ? 26 : 16)
    const gone = zone + (roomy ? 26 : 44) + lift
    return {
      w, roomy, left, inner, outer, pitch, high, wheel, lift, zone, border: (inner + outer) / 2,
      row: { tank, ship, gone }, size: w < 620 ? 15 : 17, h: gone + 14, x: i => left + i * pitch,
    }
  }

  const looks = {
    ours: { body: { fill: 'goods', line: 'goods-edge', size: 1.5 }, tone: 'on-goods' },
    gone: { body: { fill: 'soft' }, tone: 'ground' },
    ghost: { body: { fill: 'zone', line: 'ink', dash: '6 5', size: 3 }, tone: 'ink', puzzle: true },
    extra: { body: { fill: 'goods', line: 'ink', dash: '6 5', size: 3 }, tone: 'on-goods', puzzle: true },
  }
  const wagon = (f, x, rail, look = 'ours', fade) => {
    const { body, tone, puzzle } = looks[look]
    const top = rail - f.lift, wide = f.pitch - 8, axle = rail - f.wheel - 1.5, middle = [x + f.pitch / 2, top + f.high / 2]
    return G.group([
      look !== 'ghost' && [
        G.rule(x - 1, top + f.high - 8, x + f.pitch + 1, top + f.high - 8, { tone: 'ink', size: 4 }),
        [0.24, 0.76].map(k => G.dot(x + 4 + wide * k, axle, f.wheel, { fill: 'ink' })),
      ],
      G.box(x + 4, top, wide, f.high, { r: 7, ...body }),
      puzzle ? G.text(...middle, '?', { size: f.high * 0.56, weight: 800, at: 'middle', mid: true, tone }) : G.icon('water', ...middle, f.high * 0.55, { tone }),
    ], { fade })
  }

  const loop = (f, from, to, turn, start, end) => G.path([[start, f.row[from]], [turn, f.row[from]], [turn, f.row[to]], [end, f.row[to]]], { r: 34 })
  const rails = f => {
    const lines = [
      G.path([[f.left - 4, f.row.tank], [f.w, f.row.tank]]),
      loop(f, 'tank', 'ship', f.inner, f.left - 4, f.left - 4),
      loop(f, 'tank', 'gone', f.outer, f.left - 4, f.left - 4),
    ]
    return [
      lines.map(({ d }) => G.shape(d, { line: 'goods-edge', size: 6.5, cap: 'butt' })),
      lines.map(({ d }) => G.shape(d, { line: 'goods', size: 4, cap: 'butt' })),
      Object.values(f.row).map(rail => G.rule(f.left - 4, rail - 15, f.left - 4, rail + 4, { tone: 'ink', size: 5 })),
    ]
  }

  const rolling = (f, event, before, ride) => range(event.n ?? 0).map(j => {
    const end = f.x(before[event.to] + j) + f.pitch / 2
    const starts = { tank: f.x(before.tank - 1 - j) + f.pitch / 2, sellers: f.w + 30 + j * f.pitch, works: f.inner - f.high }
    const start = starts[event.from]
    const path = event.from === 'tank'
      ? loop(f, 'tank', event.to, event.to === 'gone' ? f.outer : f.inner, start, end)
      : G.path([[start, f.row.tank], [end, f.row.tank]])
    const { x, y } = path.at(ride)
    return wagon(f, x - f.pitch / 2, y, event.to === 'gone' && ride * path.long > f.border - start ? 'gone' : 'ours')
  })

  const parked = (f, place, n) => range(Math.max(0, n)).map(i => wagon(f, f.x(i), f.row[place], place === 'gone' ? 'gone' : 'ours'))

  const counting = (f, s, seen) => {
    const sure = Math.min(s.count, books)
    return [
      parked(f, 'tank', sure),
      range(books - sure, sure).map(i => [seen < 1 && wagon(f, f.x(i), f.row.tank, 'ours', 1 - seen), seen > 0 && wagon(f, f.x(i), f.row.tank, 'ghost', seen)]),
      range(s.count - sure, sure).map(i => wagon(f, f.x(i), f.row.tank, 'extra', seen)),
    ]
  }

  const names = f => [
    ['tank', ...f.roomy ? ['Aurora', 'the tank'] : ['Aurora’s tank', '']], ['ship', 'On the ship', 'still ours'], ['gone', 'Gone', 'used or spilled'],
  ].map(([place, title, also]) => {
    const middle = f.row[place] - f.lift / 2, above = place === 'tank' ? 24 : f.row[place] - f.lift - 12
    return f.roomy
      ? [G.text(20, middle - 2, title, { size: 17, weight: 700 }), G.text(20, middle + 17, also, { size: 14, tone: 'soft' })]
      : [G.text(f.left + 4, above, title, { size: 15, weight: 700 }), G.text(f.left + 11 + G.width(title, 15, 700), above, also, { size: 14, tone: 'soft' })]
  })

  const together = (f, units) => {
    const text = `ogether: ${count(units, 'unit')}`
    return G.text(f.inner - 24, f.row.ship - f.lift + f.high / 2, [`Tank and ship t${text}`, `T${text}`],
      { size: f.size, weight: 700, at: 'end', mid: true, room: f.inner - 40 - f.x(2) })
  }

  const difference = (f, n, told, slot, fade) => {
    const y = f.row.tank - f.lift
    return n !== 0 && fade > 0 && (f.roomy
      ? G.text(f.x(slot) + 14, y + f.high / 2, `${signed(n)}, ${told}`, { size: 18, weight: 800, mid: true, fade })
      : G.text(f.border - 24, y - 20, `${signed(n)}, ${told}`, { size: f.size, weight: 800, at: 'end', fade }))
  }

  const said = (f, n) => G.span(f.x(0) + 4, f.x(n) - 4, f.row.tank - f.lift - 12, { label: `The books say ${Math.round(n)}`, at: 'start', size: f.size })
  const found = (f, s, seen) => {
    const y = f.row.tank + 24, start = f.x(0) + 4, end = mix(start, f.x(s.count) - 4, clamp(s.ride / 0.75, 0, 1))
    return [
      G.group([
        G.span(start, end, y, { side: 'below' }),
        seen > 0 && G.text(start, y + 12 + f.size, `The count finds ${s.count}`, { size: f.size, weight: 700, fade: seen }),
      ]),
      G.knob(end, y, { r: 15, grab: 'count', label: 'Units found in the tank', now: s.count, low: fewest, high: slots }),
    ]
  }

  const sum = [yards[0].tank, ...day.slice(1, last).map(event => change(event, 'tank'))]
    .map((n, i) => i ? `${n < 0 ? '\u2212' : '+'} ${Math.abs(n)}` : n).join(' ')
  const turn = at => `the books go from ${yards[at - 1].tank} to ${yards[at].tank}`
  const stories = [
    () => `At dawn somebody counts ${word(yards[0].tank)} units of water in Aurora’s tank. Each wagon is one unit.`,
    at => `Guests use two units. Used water crosses our border and is gone for good, so ${turn(at)}.`,
    at => `Sellers deliver three units. They cross the border the other way, so ${turn(at)}.`,
    at => `Two units leave by ship for Borealis, our other station. The tank loses two, the ship gains two, and together they are still ${ours(yards[at])}.`,
    at => `Aurora melts some ice and makes one unit. Made water joins the tank like bought water, so ${turn(at)}.`,
    at => `One unit spills, and somebody writes it down. A loss that is written down is explained, so ${turn(at)}.`,
    (_, off) => off < 0 ? `${sum} = ${books}, but somebody looks into the tank and finds ${books + off}. The report shows ${signed(off)} until somebody can explain it.`
      : off > 0 ? `${sum} = ${books}, but the tank holds ${books + off}. Water that nobody can explain is a question too, so the report shows ${signed(off)}.`
      : `${sum} = ${books}, and somebody looks into the tank and finds ${books}. Two independent answers agree.`,
  ]
  const verdict = ({ at, count: found }) => {
    const off = found - books
    return at === 0 ? { state: 'holds', word: 'Counted', figure: count(yards[0].tank, 'unit'), note: 'The day starts from a real count.' }
      : at < last ? { state: 'unknown', word: 'Not counted yet', note: `The books expect ${count(yards[at].tank, 'unit')} in the tank.` }
      : off ? { state: 'unknown', word: 'Unexplained', figure: `${signed(off)} ${Math.abs(off) === 1 ? 'unit' : 'units'}`, note: 'The report shows it, with its sign.' }
      : { state: 'holds', word: 'It matches', figure: `${books} = ${found}`, note: 'The books and the tank agree.' }
  }

  const ride = (from, to) => range(to - from, from + 1).flatMap(at => [{ set: { at, ride: 0 }, ms: 0 }, { set: { ride: 1 }, ms: 1100 }, { set: {}, ms: 300 }])

  G.figure('stock', {
    claim: 'The books say six and the tank holds five',
    rule: ['203', '801'],
    state: { at: last, ride: 1, count: 5 },
    draw(s, v) {
      const f = frame(v), at = Math.round(s.at)
      const event = day[at], yard = yards[at], before = yards[Math.max(0, at - 1)]
      const still = place => event.to === place ? before[place] : yard[place]
      const counted = at === last
      const joined = clamp(counted ? s.ride * 4 - 3 : event.from === 'tank' ? s.ride * 4 : s.ride * 10 - 9, 0, 1)
      return {
        h: f.h,
        body: [
          G.group([
            G.zone(0, 0, f.border, f.zone, f.roomy ? { label: 'Ours' } : { cut: 14 }), rails(f), names(f),
            said(f, mix(before.tank, yard.tank, joined)),
            !counted && together(f, Math.round(mix(ours(before), ours(yard), joined))),
            counted ? difference(f, s.count - books, 'unexplained', Math.max(books, s.count), joined) : difference(f, change(event, 'tank'), event.told, yard.tank, clamp(joined * 3 - 2, 0, 1)),
            event.from === 'works' && G.icon('works', f.inner - f.high, f.row.tank - f.high * 0.6, f.high * 1.2),
            counted ? counting(f, s, joined) : parked(f, 'tank', still('tank')),
            parked(f, 'ship', still('ship')), parked(f, 'gone', still('gone')), rolling(f, event, before, s.ride),
          ]),
          counted && found(f, s, joined),
        ],
      }
    },
    grab: { count: (now, p, _, v) => ({ count: clamp(Math.round((p.x - frame(v).left) / frame(v).pitch), fewest, slots) }) },
    nudge: { count: (now, { by }) => ({ count: clamp(now.count + by, fewest, slots) }) },
    pick: { at: (now, to) => to > now.at ? ride(now.at, to) : { set: { at: to, ride: 1 }, ms: 0 } },
    press: { play: () => [{ set: { at: 0, ride: 1 }, ms: 0 }, { set: {}, ms: 500 }, ...ride(0, last)] },
    say: s => stories[s.at](s.at, s.count - books),
    sign: verdict,
    controls: [{ kind: 'steps', key: 'at', label: 'The day', names: day.map(event => event.name) }, { kind: 'press', name: 'play', label: 'Play the day' }],
    table: s => ({
      head: ['', 'Aurora’s tank', 'On the ship', 'Gone', 'Ours together'],
      rows: [
        ...yards.slice(0, last).map((yard, i) => [day[i].name, yard.tank, yard.ship, yard.gone, ours(yard)]),
        ['Count', s.count, '', '', ''],
        ['Unexplained', signed(s.count - books), '', '', ''],
      ],
    }),
  })
}
