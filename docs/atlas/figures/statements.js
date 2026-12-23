{
  const { G } = globalThis
  const { gaiap, h, cr, amount } = G
  const price = 1400, fare = 1300, landed = 10000, full = 10

  const facts = guests => {
    const b = gaiap.run(gaiap.books(), [
      { capital: { amount: 20000 } }, { buy: { units: full, landed } }, { service: { units: guests, collected: guests * fare } },
      { unidentifiedIn: { amount: 900 } }, { restrictCash: { amount: 2000 } },
    ])
    const offers = { delivered: G.range(guests + 1).map(() => price), complete: true }
    const { restore, expand } = gaiap.station({ free: b.cash, receipts: b.revenue, required: guests, offers, slots: { exactCount: { quantity: guests + 1 } } })
    return {
      owners: b.contributions, guests: b.revenue, bought: -landed, unknown: b.pendingIn, used: -b.used,
      free: b.cash, locked: b.restricted, water: b.basis, cash: b.cash + b.restricted, earned: gaiap.earnings(b), ours: gaiap.netAssets(b),
      again: b.revenue, restock: -gaiap.costOf(offers, guests), left: restore.margin, grow: expand.margin,
    }
  }
  const between = guests => {
    const mixed = G.mix(facts(Math.floor(guests)), facts(Math.ceil(guests)), guests % 1)
    return Object.fromEntries(Object.entries(mixed).map(([k, x]) => [k, G.snap(x, 100)]))
  }

  const units = (n, kind = '') => `${G.word(n)} ${kind}unit${n === 1 ? '' : 's'}`
  const whole = ['Net assets, all that is ours', 'Net assets']
  const agrees = (total, note) => ({ state: 'holds', word: 'Pages agree', figure: cr(total), note })
  const pages = [
    { title: 'Financial position', short: 'Position', view: 'What stands at our stops', end: 'ours',
      rows: { free: ['Cash, free to spend'], locked: ['Cash, locked'], water: n => [`Water, ${units(full - n)}`], ours: whole },
      say: f => `Position counts what stands at our stops when the day ends. ${cr(f.free)} is free, ${cr(f.locked)} is locked, and the water left in the tank still carries the ${cr(f.water)} it cost.`,
      sign: f => agrees(f.ours, 'Changes in net assets ends on the same number.') },
    { title: 'Performance', short: 'Performance', view: 'What the day’s work moved', end: 'earned',
      rows: { guests: ['Guests paid'], used: ['Cost of the water used', 'Water used'], earned: ['Earned'] },
      say: f => `Performance reads only the day’s work. Guests paid ${cr(f.guests)} and the water they used had cost ${cr(-f.used)}, so the station earned ${cr(f.earned)}.`,
      sign: f => agrees(f.earned, 'Changes in net assets takes over the same number.') },
    { title: 'Cash flows', short: 'Cash flows', view: 'Every train that stopped at cash', end: 'cash',
      rows: { owners: ['Owners paid in'], bought: ['Water bought'], guests: ['Guests paid'], unknown: ['Unexplained'], cash: ['Cash at the close'] },
      say: f => `Cash flows lists every train that stopped at cash: ${cr(f.owners + f.guests + f.unknown)} came in and ${cr(-f.bought)} went out. The water used is missing here, because no cash moved.`,
      sign: f => agrees(f.cash, `Position shows it as ${amount(f.free)} free and ${amount(f.locked)} locked.`) },
    { title: 'Changes in net assets', short: 'Changes', view: 'Every train that crossed our border', end: 'ours', also: ['guests', 'used', 'border'],
      rows: { owners: ['Owners paid in'], earned: (n, f) => [`Earned, ${amount(f.guests)} less ${amount(-f.used)}`], unknown: ['Unexplained'], ours: whole },
      say: f => `Only a train that crosses the border changes how much is ours. Buying water never crossed it, so this page does not mention the ${cr(-f.bought)}.`,
      sign: f => agrees(f.ours, 'Position counts the same number at the stops.') },
    { title: 'The wheel', short: 'Wheel', view: 'What must run again tomorrow', end: 'left', day: 'second day',
      rows: { again: ['Guests pay again'], restock: n => [`${G.capital(units(n, 'new '))} at ${cr(price)}`, `${G.capital(units(n))} at ${cr(price)}`], left: ['Left after restocking'] },
      say: (f, n) => `Hollow trains have not left yet. If the same ${n === 1 ? 'guest returns' : `${G.word(n)} guests return`} and a unit costs ${cr(price)}, restocking takes ${cr(-f.left)} from savings, and one more unit to grow makes it ${cr(-f.grow)}.`,
      sign: f => ({ state: 'draws', word: 'Runs down', figure: cr(f.left), note: `${cr(-f.left)} must come from savings.` }) },
    { title: 'Notes and exceptions', short: 'Notes', view: 'What the map cannot settle', also: ['border'],
      rows: { unknown: ['Nobody knows who sent it'], locked: ['Kept back for repairs'], restock: [`The ${cr(price)} a unit is only an offer`, 'Only an offer so far'], ours: ['Aurora only, Borealis is left out', 'Aurora only'] },
      say: f => `The notes say what the amounts leave open. Nobody has explained ${cr(f.unknown)}, ${cr(f.locked)} may not be spent, ${cr(price)} is only an offer, and the other station is not in here.`,
      sign: f => ({ state: 'unknown', word: 'Unexplained', figure: cr(f.unknown), note: 'It keeps its own line until a receipt explains it.' }) },
  ]
  const written = (text, n, f) => typeof text === 'function' ? text(n, f) : text
  const entry = (k, n, f) => written(pages.find(page => k in page.rows).rows[k], n, f)[0]
  const called = (k, n, f) => `${k === 'unknown' ? 'No idea: unexplained' : entry(k, n, f)}, ${cr(f[k])}`
  const prints = (i, k) => k in pages[i].rows
  const reads = (i, k) => prints(i, k) || !!pages[i].also?.includes(k)
  const within = { guests: ['earned'], used: ['earned'], again: ['left'], restock: ['left'], border: ['ours'] }
  const follows = (k, look) => k === look || !!within[k]?.includes(look)

  const amounts = {
    owners: { shape: 'train', tone: 'fund', plus: true, why: f => `Owners put in ${cr(f.owners)}, which crossed our border and stopped at cash. Performance leaves it out, because nobody earned it.` },
    guests: { shape: 'train', tone: 'trade', plus: true, why: f => `Guests paid ${cr(f.guests)} for the day’s work, so Performance prints it. Cash flows prints the same train because it stopped at cash.` },
    bought: { shape: 'train', tone: 'trade', why: f => `Only Cash flows prints the ${cr(-f.bought)} paid for water. The credits turned into water and never crossed our border, so nothing was earned or lost.` },
    used: { shape: 'train', tone: 'trade', why: f => `The water used had cost ${cr(-f.used)}. Performance prints it and Cash flows does not, because the water was paid for when it was bought.` },
    unknown: { shape: 'loose', tone: 'ink', style: 'hidden', plus: true, why: f => `Nobody knows why ${cr(f.unknown)} arrived, so Performance leaves it out and a note says so. It still counts as cash and as ours until someone explains it.` },
    again: { shape: 'planned', tone: 'trade', style: 'planned', plus: true, why: f => `The same guests would pay ${cr(f.again)} again. That is a plan and has not happened, so the line is hollow and no other page counts it.` },
    restock: { shape: 'planned', tone: 'trade', style: 'planned', why: (f, n) => `${G.capital(units(n, 'new '))} at ${cr(price)} would cost ${cr(-f.restock)}. Nobody has paid that yet, so a note calls the price an offer.` },
    free: { shape: 'stop', why: f => `${cr(f.free)} is cash that may be spent today. Position is the only page that splits the cash into free and locked.` },
    locked: { shape: 'stop', why: f => `${cr(f.locked)} is cash kept back for repairs. Position counts it as ours, and a note says why nobody may spend it.` },
    water: { shape: 'stop', why: (f, n) => `The ${units(full - n)} of water in the tank still ${full - n === 1 ? 'carries' : 'carry'} the ${cr(f.water)} paid for ${full - n === 1 ? 'it' : 'them'}. A dearer offer tomorrow changes nothing here.` },
    cash: { shape: 'stop', why: f => `${cr(f.cash)} is all the cash there is. Position prints the same cash in two lines, ${cr(f.free)} free and ${cr(f.locked)} locked.` },
    earned: { shape: 'result', plus: true, why: f => `${cr(f.guests)} came in for the day’s work and ${cr(-f.used)} was used up, so ${cr(f.earned)} was earned. Performance ends with it, and Changes in net assets takes it over.` },
    left: { shape: 'result', plus: true, why: f => `Tomorrow brings ${cr(f.again)} and restocking takes ${cr(-f.restock)}. The ${cr(-f.left)} between them must come from savings.` },
    ours: { shape: 'zone', why: f => `${cr(f.ours)} is everything inside the border, and nothing is owed. Position adds up the stops, Changes in net assets adds up the crossings, and a note says whose border it is.` },
  }
  const traced = (k, f) => {
    const on = pages.filter(page => k in page.rows).map(page => page.short)
    return { state: 'holds', word: `On ${G.word(on.length)} page${on.length === 1 ? '' : 's'}`, figure: cr(f[k]), note: `${on.length > 1 ? 'The same number' : 'It appears'} in ${G.list(on)}.` }
  }

  const plan = (x, y, w, high, below) => {
    const X = part => Math.round(x + part * w), Y = part => Math.round(y + part * high)
    const cash = [X(0.4), Y(0.5)], water = [X(0.72), Y(0.5)], locked = [X(0.4), Y(1)], used = [X(1), Y(0.5)], rise = Y(0.5) - Y(0)
    const owners = [X(0), Y(0)], guests = [X(0), Y(0.5)], unknown = [X(0), Y(1)]
    const up = Math.round(high * 0.34), left = X(0.21), right = X(0.87), top = cash[1] - up, foot = Y(1) + below
    const reach = cash[0] - left, corner = Math.max(0, (up + 26 - reach) / 2), half = [(cash[0] + water[0]) / 2 + 5, cash[1]]
    return {
      left, right, foot, gate: Y(0.83), zone: [left, top, right - left, foot - top], stop: { owners, guests, unknown, cash, locked, water, used },
      way: {
        owners: [owners, [cash[0] - rise, Y(0)], cash], unknown: [unknown, [cash[0] - rise, Y(1)], cash],
        guests: [guests, cash], bought: [cash, water], used: [water, used], again: [guests, cash], restock: [cash, water],
      },
      mark: {
        owners: [cash[0] - up + corner, top + corner], unknown: [left, cash[1] + Math.min(rise, reach)], guests: [left, cash[1]], again: [left, cash[1]], used: [right, cash[1]],
        bought: half, restock: half, free: cash, left: cash, locked, water, cash: [cash[0], Y(0.75)], earned: [half[0], Y(0.7)], ours: [right - below * 0.86, Y(1) + 2],
      },
    }
  }

  const printed = (k, value) => amount(value, { sign: amounts[k].plus })
  const span = (k, value, size) => Math.max(size * 2, G.width(printed(k, value), size, 800) + size * 1.25)
  const token = (k, value, [x, y], size, fade, quiet) => {
    const { shape, tone } = amounts[k]
    const wide = span(k, value, size), high = size * 1.7, left = x - wide / 2, top = y - high / 2
    const round = (wide + high) * 2 - 21, dash = round / Math.round(round / 9)
    const body = quiet ? G.box(left, top, wide, high, { r: 5, fill: 'zone' }) : {
      train: () => [G.box(left - 2, top - 2, wide + 4, high + 4, { r: 7, fill: 'ground' }), G.box(left, top, wide, high, { r: 5, fill: tone })],
      planned: () => G.box(left + 1.5, top + 1.5, wide - 3, high - 3, { r: 5, fill: 'ground', line: tone, size: 3 }),
      loose: () => G.box(left + 1, top + 1, wide - 2, high - 2, { r: 5, fill: 'ground', line: tone, dash: `${dash * 0.58} ${dash * 0.42}` }),
      stop: () => G.box(left + 2, top + 1, wide - 4, high - 2, { r: high / 2, fill: 'ground', line: 'ink', size: 4 }),
      result: () => G.box(left, top, wide, high, { fill: value < 0 ? 'short' : 'ink' }),
      zone: () => G.zone(left + 1, top + 1, wide - 2, high - 2, { cut: 7, line: 'ink' }),
    }[shape]()
    return G.group([body, G.text(x, y, printed(k, value), { size, weight: 800, at: 'middle', mid: true, tone: quiet ? 'soft' : shape === 'train' || shape === 'result' ? 'ground' : 'ink' })], { fade })
  }

  const ghost = (map, k, size) => G.shape(G.path(map.way[k]).d, { line: 'rule', size: size / 2, dash: k === 'unknown' && `${size * 0.8} ${size * 0.6}`, cap: 'butt' })
  const line = (map, k, level, size) => level > 0 && G.track(map.way[k], { tone: amounts[k].tone, size, style: amounts[k].style, fade: level })
  const border = (map, level, size) => level > 0 && G.zone(...map.zone, { cut: size * 7, fill: 'none', line: 'ink', size, fade: level })
  const vault = ({ stop: { cash, locked } }, r, o) => G.box(cash[0] - r, cash[1] - r, r * 2, locked[1] - cash[1] + r * 2, { r, ...o })

  const small = (map, on, slim) => {
    const size = slim ? 3 : 4, r = slim ? 2.6 : 3.4, { stop } = map
    const lit = { owners: on('owners'), unknown: on('unknown'), used: on('used'), guests: on('guests') || on('again'), cash: on('left') }
    const held = [['free', stop.cash], ['locked', stop.locked], ['water', stop.water]]
    return [
      G.zone(...map.zone, { cut: size * 2.6 }), border(map, on('border'), 1.6), G.rule(...stop.cash, ...stop.locked, { tone: 'rule', size: size / 2 }),
      ['owners', 'unknown', 'guests', 'bought', 'used'].map(k => ghost(map, k, size)), Object.keys(map.way).map(k => line(map, k, on(k), size)),
      Object.entries(stop).map(([k, spot]) => G.dot(...spot, r, { line: lit[k] ? 'ink' : 'rule', size: 2 })),
      held.map(([k, spot]) => on(k) > 0 && G.dot(...spot, r + 1.6, { fill: 'ink' })), on('cash') > 0 && vault(map, r + 2, { fill: 'ink' }),
    ]
  }

  const tied = (k, base, live, o) => h`<g data-own="${k}" data-tie="${[k, ...within[k] ?? []].join(' ')}">${G.group([base, h`<g class="live">${live}</g>`], { ...o, tap: `look:${k}` })}</g>`
  const hover = view => G.raw(`<style>[data-tie] :is(.live, .row) { transition: opacity 0.15s } @media (hover: hover) { ${Object.keys(amounts).filter(k => reads(view, k)).map(k =>
    `svg:has([data-own="${k}"]:hover, [data-own="${k}"] > :focus-visible) [data-tie]:not([data-tie~="${k}"]) { & .live { opacity: 0 } & .row > text, & > g > text { fill: var(--soft) } }`).join(' ')} }</style>`)

  const along = (points, [x, y], part) => {
    const path = G.path(points), far = t => Math.hypot(path.at(t).x - x, path.at(t).y - y)
    const spot = path.at(part * G.range(100).reduce((best, i) => far(i / 99) < far(best) ? i / 99 : best, 0))
    return [spot.x, spot.y]
  }

  const names = {
    owners: { text: 'Owners' }, guests: { text: 'Guests' }, used: { text: 'Used' }, unknown: { text: 'No idea', y: 33 },
    cash: { text: 'Cash', x: 14, shift: -8, halo: 'zone' }, water: { text: 'Water', halo: 'zone' }, locked: { text: 'Locked', y: 33, shift: 8, halo: 'zone' },
  }
  const name = ({ map, open }, k, level) => {
    const { text, x = 0, y = -26, shift = 0, halo = true } = names[k], at = map.stop[k]
    return G.text(at[0] + x, at[1] + y + shift * open, text, { size: 15, weight: 700, at: 'middle', halo, tone: level > 0.5 ? 'ink' : 'soft' })
  }
  const pad = ([x, y], wide = 48, high = 48) => G.box(x - wide / 2, y - high / 2, wide, high, { fill: 'transparent' })
  const dot = ({ r }, at, o) => G.dot(...at, r, { line: 'rule', size: 4.5, ...o })
  const seat = ({ f, on, spot, size }, k) => on(k) > 0 && token(k, f[k], spot(k), size, on(k))
  const place = (c, k, base, live) => tied(k, base, [live, seat(c, k)], { label: called(k, c.n, c.f) })

  const way = (c, k, end) => {
    const { map, on, fat } = c, stop = map.stop[end]
    return place(c, k, [
      G.shape(G.path(map.way[k]).d, { line: 'transparent', size: 34 }), pad(map.mark[k], 48, 34), ghost(map, k, fat), end && [dot(c, stop), name(c, end, on(k))],
    ], [line(map, k, on(k), fat), end && on(k) > 0 && dot(c, stop, { line: 'ink', fade: on(k) })])
  }
  const tank = c => place(c, 'water', [pad(c.map.stop.water), dot(c, c.map.stop.water), name(c, 'water', c.on('water'))])
  const lock = c => {
    const { map: { gate, stop: { cash, locked } }, on, open, fat, slim } = c
    return place(c, 'locked', [
      pad(locked), G.rule(...cash, ...locked, { tone: 'rule', size: fat / 2 }), G.gate(cash[0], gate, { upright: false, long: slim ? 20 : 26, tone: on('locked') > 0.5 ? 'ink' : 'rule' }),
      dot(c, locked), name(c, 'locked', Math.max(on('locked'), open)),
    ])
  }
  const till = c => {
    const { map, map: { stop: { cash }, mark }, f, n, on, open, size } = c, k = open > 0 ? 'cash' : on('left') > 0 ? 'left' : 'free'
    const all = () => G.group([vault(map, size * 1.4, { fill: 'ground', line: 'ink', size: 4 }), G.text(...mark.cash, printed('cash', f.cash), { size, weight: 800, at: 'middle', mid: true })], { fade: open })
    return tied(k, [pad(cash), dot(c, cash), name(c, 'cash', Math.max(on('free'), open, on('left')))], [open > 0 && all(), seat(c, 'free'), seat(c, 'left')], { label: called(k, n, f) })
  }
  const gain = c => {
    const { map: { left, right, stop: { cash }, mark }, on, size } = c, from = left + size * 1.1, to = right - size * 1.1, top = cash[1] + size, dip = mark.earned[1]
    return on('earned') > 0 && place(c, 'earned', null, G.shape(G.path([[from, top], [from, dip], [to, dip], [to, top]], { r: 10 }).d, { line: 'ink', size: 2.5, fade: on('earned') }))
  }
  const ours = c => {
    const { map: { right, stop: { cash }, mark: { ours: [x, y] } }, on, size } = c, side = x - size * 1.6 - 9, look = { size: 15, weight: 700, tone: on('ours') > 0.5 ? 'ink' : 'soft' }
    return place(c, 'ours', [pad([right - 56, y], 90, 36), side - 34 > cash[0] + size * 1.2 ? G.text(side, y + 5, 'Ours', { ...look, at: 'end' }) : G.text(x, y + size + 13, 'Ours', { ...look, at: 'middle' })])
  }
  const chart = c => {
    const { map, on } = c
    return [
      G.zone(...map.zone, { cut: 26 }), h`<g data-tie="ours"><g class="live">${border(map, on('border'), 3.5)}</g></g>`,
      way(c, 'owners', 'owners'), way(c, 'unknown', 'unknown'), way(c, on('again') > on('guests') ? 'again' : 'guests', 'guests'),
      way(c, on('restock') > on('bought') ? 'restock' : 'bought'), way(c, 'used', 'used'), lock(c), tank(c), gain(c), till(c), ours(c),
    ]
  }

  const ease = t => G.clamp(t, 0, 1) ** 2 * (3 - 2 * G.clamp(t, 0, 1))
  const sheet = (page, { x, y, w, row, size, f, n, look, print, from, slim }) => {
    const rows = Object.entries(page.rows), end = x + w, top = y + (slim ? 72 : 76)
    const level = i => top + row * (i + 0.5) + (rows[i][0] === page.end ? 4 : 0)
    return {
      foot: level(rows.length - 1) + row / 2,
      body: [
        G.text(x, y + 18, [page.title, page.short], { size: slim ? 20 : 22, weight: 800, room: w }), G.text(x, y + 39, page.view, { size: 15, tone: 'soft', room: w }),
        G.box(x, top - 26, w, 24, { fill: 'ink' }), G.text(x + 10, top - 14, `Aurora, ${page.day ?? 'first day'}`, { size: 14, weight: 600, tone: 'ground', mid: true }), G.text(end - 10, top - 14, 'cr', { size: 14, weight: 600, tone: 'ground', at: 'end', mid: true }),
        rows.map(([k], i) => i > 0 && (k === page.end ? G.rule(x, level(i) - row / 2 - 2, end, level(i) - row / 2 - 2, { tone: 'ink', size: 2 }) : G.rule(x, level(i) - row / 2, end, level(i) - row / 2))),
        rows.map(([k, text], i) => {
          const t = ease((print - 0.34 - i * 0.06) / 0.42), wide = span(k, f[k], size), quiet = Boolean(look && look !== k)
          return tied(k, h`<g class="row">${[
            G.box(x, level(i) - row / 2, w, row, { fill: 'transparent' }),
            G.text(x, level(i), written(text, n, f), { size: 16, weight: k === page.end ? 800 : 500, tone: quiet ? 'soft' : 'ink', mid: true, fade: t, room: w - wide - 8 }),
            t > 0 && token(k, f[k], G.mix(from[k], [end - wide / 2, level(i)], t), size, null, quiet),
          ]}</g>`, null, { label: called(k, n, f), on: look === k })
        }),
      ],
    }
  }

  const badge = ({ zone: [x, top, w, high], stop, mark }, k, value, level) => {
    const spot = k === 'ours' ? [x + w / 2, top + high / 2] : mark[k], room = span(k, value, 13) / 2 + 7
    return token(k, value, [G.clamp(spot[0], stop.guests[0] + room, stop.used[0] - room), level ?? spot[1]], 13)
  }
  const tabs = ({ view, look }, f, v, { slim, deep }) => pages.map(({ title, short }, i) => {
    const step = (v.w + (slim ? 6 : 10)) / (slim ? 3 : 6), wide = step - (slim ? 6 : 10), chosen = i === view
    const x = (slim ? i % 3 : i) * step, y = 4 + (slim ? Math.floor(i / 3) * deep : 0), here = look && prints(i, look)
    const map = plan(x + 14, y + 15, wide - 28, slim ? 22 : 44, slim ? 5 : 9)
    return G.group([
      G.box(x + 1.5, y + 1.5, wide - 3, deep - 11, { r: 6, fill: 'transparent', line: chosen ? 'ink' : null, size: 3 }),
      small(map, k => Number(look ? here && k !== 'cash' && follows(k, look) : reads(i, k)), slim),
      here && badge(map, look, f[look], slim ? y + 28 : null),
      G.text(x + (v.w < 300 ? 5 : 9), y + deep - 19, [title, short], { size: v.wide ? 15 : v.w < 300 ? 13 : 14, weight: chosen ? 800 : 600, tone: chosen ? 'ink' : 'soft', room: wide - (v.w < 300 ? 7 : 14) }),
    ], { tap: `view:${i}`, on: chosen, label: title })
  })

  const printing = (set, ms) => [{ set: { ...set, print: 0 }, ms: 0 }, { set: { print: 1 }, ms, ease: t => t }]

  G.figure('statements', {
    claim: 'Six reports show the same money from six sides',
    rule: ['601', '602', '603', '604', '605', '606'],
    state: { view: 2, was: 2, print: 1, guests: 4, look: '' },
    draw(s, v) {
      const { view, was, look, guests: n } = v.now, f = between(s.guests)
      const slim = v.w < 620, deep = slim ? 74 : 106, size = slim ? 14 : 16, turn = ease(s.print / 0.45)
      const top = slim ? deep * 2 + 36 : deep + 48
      const map = plan(30, top, slim ? v.w - 60 : v.w * 0.6 - 60, slim ? 136 : 210, slim ? 42 : 48)
      const on = k => look ? Number(follows(k, look)) : G.mix(Number(reads(was, k)), Number(reads(view, k)), turn)
      const spot = k => turn < 1 && map.way[k] && !reads(was, k) ? along(map.way[k], map.mark[k], turn) : map.mark[k]
      const x = slim ? 0 : v.w * 0.6 + (v.wide ? 40 : 16)
      const page = sheet(pages[view], { x, y: slim ? map.foot + 12 : top - 22, w: v.w - x, row: slim ? 32 : 36, size, f, n, look, print: s.print, from: map.mark, slim })
      return { h: Math.max(map.foot, page.foot) + 4, body: [!look && hover(view), tabs(v.now, f, v, { slim, deep }), chart({ map, f, n, on, spot, slim, size, fat: slim ? 9 : 12, r: slim ? 8 : 10, open: on('cash') }), page.body] }
    },
    tap: {
      view: (now, i) => printing({ view: Number(i), was: now.view, look: prints(Number(i), now.look) ? now.look : '' }, 1300),
      look: (now, k) => ({ look: now.look === k ? '' : k }),
    },
    enter: now => printing({ was: now.view }, 1500),
    say: s => (s.look ? amounts[s.look].why : pages[s.view].say)(facts(s.guests), s.guests),
    sign: s => s.look ? traced(s.look, facts(s.guests)) : pages[s.view].sign(facts(s.guests)),
    controls: [{ kind: 'count', key: 'guests', label: 'Guests served', min: 1, max: 9 }],
    tries: [
      { name: 'Follow the 9 cr', set: { view: 2, look: 'unknown' } }, { name: 'Follow the profit', set: { view: 1, look: 'earned' } }, { name: 'Follow the net assets', set: { view: 0, look: 'ours' } },
    ],
    table: s => {
      const f = facts(s.guests)
      return { head: ['', ...pages.map(page => page.short)], rows: Object.keys(amounts).map(k => [entry(k, s.guests, f), ...pages.map(page => k in page.rows ? printed(k, f[k]) : '')]) }
    },
  })
}
