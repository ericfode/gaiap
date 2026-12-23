{
  const { G } = globalThis
  const { gaiap, cr, amount } = G
  const least = 50, authorized = 120, lot = 40

  const empty = { ...gaiap.books(), repaid: 0, dividends: 0, interest: 0, due: 0 }
  const distribute = (b, paid) => ({ ...b, cash: b.cash - paid, dividends: b.dividends + paid })
  const charge = (b, interest, paid) => ({ ...b, cash: b.cash - paid, interest: b.interest + interest, due: b.due + interest - paid })
  const repay = (b, principal) => ({ ...b, cash: b.cash - principal, debt: b.debt - principal, repaid: b.repaid + principal })

  const here = gaiap.stillHere
  const cameIn = b => gaiap.cameIn(b) + b.repaid
  const gone = b => gaiap.gone(b) + b.dividends + b.interest - b.due + b.repaid
  const owed = b => b.debt + b.due
  const owners = b => here(b) - owed(b)
  const earned = b => gaiap.earnings(b) - b.interest

  const arriving = [0.6, 1], leaving = [0, 0.35]
  const events = [
    {
      name: 'Sell shares', post: (b, n) => gaiap.post(b, { capital: { amount: n * 100 } }), turn: arriving,
      trains: n => [{ on: 'owners', load: cr(n * 100) }],
      sign: n => ['Not earned', n * 100, 'Owners put it in to own a part.'],
      say: n => `Owners pay ${cr(n * 100)} for ${n} shares. The till fills up, and no guest has been served yet.`,
    },
    {
      name: 'Borrow', post: b => gaiap.post(b, { loan: { principal: 5000 } }), turn: arriving,
      trains: () => [{ on: 'lenders', load: cr(5000) }],
      sign: (n, b) => ['Not earned', b.cash, 'All of it came from owners and lenders.'],
      say: (n, b) => `Owners put in ${cr(n * 100)} and lenders 50 cr. The till holds ${cr(b.cash)} before any guest has paid.`,
    },
    {
      name: 'Buy water', post: b => gaiap.post(b, { buy: { units: 10, landed: 10000 } }), turn: [0, 1],
      trains: () => [],
      sign: () => ['Not a cost yet', 10000, 'The water is still here.'],
      say: (n, b) => `Ten units of water cost 100 cr. The cash turned into water, so the station still has ${cr(here(b))}.`,
    },
    {
      name: 'Serve guests', post: b => gaiap.post(b, { service: { units: 4, collected: 5200 } }), turn: [0.4, 0.65],
      trains: () => [{ on: 'guests', load: cr(5200) }, { on: 'used', load: cr(4000), late: true }],
      sign: () => ['Net income', 1200, '52 cr from guests, less 40 cr of water.'],
      say: () => 'Four guests pay 52 cr and use up water that cost 40 cr. The 12 cr between them is the first money Aurora has earned.',
    },
    {
      name: 'Shares resold', post: b => b, turn: [0, 1],
      trains: () => [{ on: 'resale', load: `${lot} shares` }],
      sign: () => ['Reaches the till', 0, 'The buyer paid the seller.'],
      say: () => `One owner sells ${lot} shares to somebody else. The sale passes the station by, and not one bar moves.`,
    },
    {
      name: 'Dividend', post: (b, n) => distribute(b, n * 2), turn: leaving,
      trains: n => [{ on: 'owners', back: true, load: cr(n * 2) }],
      sign: n => ['Not a cost', n * 2, 'Owners take out part of what is theirs.'],
      say: n => `A dividend is a payment to the owners, here 0.02 cr a share. The till and their part shrink by ${cr(n * 2)}, and what was earned stays.`,
    },
    {
      name: 'Interest', post: b => charge(b, b.debt * 5 / 100, 100), turn: leaving,
      trains: () => [{ on: 'lenders', back: true, load: cr(100) }],
      sign: () => ['A cost', 250, '1 cr is paid, 1.50 cr is still owed.'],
      say: () => 'Interest is the price of the loan, here 2.50 cr. All of it comes off what was earned, even the 1.50 cr that is not paid yet.',
    },
    {
      name: 'Repay', post: b => repay(b, 3000), turn: leaving,
      trains: () => [{ on: 'lenders', back: true, load: cr(3000) }],
      sign: () => ['Not a cost', 3000, 'It was only borrowed.'],
      say: (n, b) => `30 cr of the loan goes back, so the till and the debt shrink together. The owners still have ${cr(owners(b))}.`,
    },
  ]
  const served = 3, resold = 4
  const books = (at, n) => events.slice(0, at + 1).reduce((b, event) => event.post(b, n), empty)
  const most = here(books(served, authorized))
  const whole = b => Object.fromEntries(Object.entries(b).map(([k, x]) => [k, G.snap(x, 100)]))
  const glide = x => {
    const t = G.clamp(x, 0, 1)
    return t * t * (3 - 2 * t)
  }
  const ride = at => [{ set: { at, ride: 0 }, ms: 0 }, { set: { ride: 1 }, ms: at === resold ? 2400 : 1800, ease: t => t }]

  const words = b => {
    const [line, stack] = [' ', '\n'].map(gap => ['Owed back', 'Owed'].map(word => word + gap + cr(owed(b))))
    return {
      till: [`In the till ${cr(b.cash)}`, `Till ${cr(b.cash)}`, `Till ${amount(b.cash)}`],
      water: [`Water ${cr(b.basis)}`, `Water ${amount(b.basis)}`, amount(b.basis)],
      owners: [`Belongs to the owners ${cr(owners(b))}`, `The owners' ${cr(owners(b))}`, `The owners'\n${cr(owners(b))}`, `Owners'\n${cr(owners(b))}`],
      owed: line, beside: line, owedStack: stack, besideStack: [...stack, `Owed\n${amount(owed(b))}`],
    }
  }
  const broad = (text, size) => Math.max(...text.split('\n').map(line => G.width(line, size, 700)))

  const wide = w => {
    const size = w < 760 ? 15 : 17
    const from = Math.round(w * 0.066), to = w - from, turn = Math.round(w * 0.148)
    const left = Math.round(w * 0.168), right = w - Math.round(w * 0.13)
    const x = left + 24, y = 132, high = 46, y0 = 50, y1 = y + high / 2, y2 = 262
    const stops = { owners: [from, y0], lenders: [from, y1], guests: [from, y2], used: [to, y1], buyer: [to, y0] }
    return {
      high: 312, size: 11, label: size, knob: 18, below: 53, stops, debt: ['owed', 'beside', 'owedStack', 'besideStack'],
      bar: { x, y, high, px: (right - left - 48) / most, end: right },
      zone: [left, 80, right - left, 232], title: [x, 116],
      lines: {
        owners: [[from, y0], [turn, y0], [turn, y1 - 14], [x + 6, y1 - 14]],
        lenders: [[from, y1], [x + 6, y1]],
        guests: [[from, y2], [turn, y2], [turn, y1 + 14], [x + 6, y1 + 14]],
        used: [[to, y1]],
        resale: [[from, y0], [to, y0]],
      },
      names: Object.fromEntries(Object.entries(stops).map(([k, [sx, sy]]) => [k, [sx, sy - 20, 'middle']])),
      loads: { lenders: [28, 0, 0.45], guests: [28, 0, 0.45], used: [28, 0.15, 0.8], resale: [28, 0.15, 0.8] },
      tags: { owners: [from + G.width('Owners', size, 700) / 2 + 10, y0 - 20] },
    }
  }
  const tall = w => {
    const x = 18, y = 212, high = 42, y0 = 58, y1 = 104, y2 = 148, y3 = 398, near = 134, end = w - 14
    return {
      high: 426, size: 9, label: 15, knob: 15, below: 17, debt: ['owed', 'owedStack', 'beside', 'besideStack'],
      bar: { x, y, high, px: (w - 56) / most, end: w - 30 },
      zone: [0, 172, w - 30, 196], title: [x + 64, 201],
      stops: { owners: [x + 11, y0], lenders: [near, y1], guests: [near, y2], used: [end, y3], buyer: [end, y0] },
      lines: {
        owners: [[x + 11, y0], [x + 11, y + 6]],
        lenders: [[near, y1], [x + 24, y1], [x + 24, y + 6]],
        guests: [[near, y2], [x + 37, y2], [x + 37, y + 6]],
        used: [[end, y + high / 2], [end, y3]],
        resale: [[x + 11, y0], [end, y0]],
      },
      names: {
        owners: [x, 19, 'start'], lenders: [near + 20, y1 + 5, 'start'], guests: [near + 20, y2 + 5, 'start'],
        used: [end - 20, y3 + 5, 'end'], buyer: [w - 2, 19, 'end'],
      },
      loads: { used: [-20, 0.38, 0.88], resale: [28, 0.15, 0.8] },
      tags: { owners: [x + 31, y0 + 5], lenders: [near + 28 + G.width('Lenders', 15, 700), y1 + 5], guests: [near + 28 + G.width('Guests', 15, 700), y2 + 5] },
    }
  }
  const lineOf = {
    owners: { tone: 'fund', since: 0 }, lenders: { tone: 'fund', since: 1 }, guests: { tone: 'trade', since: served }, used: { tone: 'trade', since: served }, resale: { tone: 'fund' },
  }
  const layout = w => w < 620 ? tall(w) : wide(w)

  const scene = s => {
    const at = Math.round(s.at), { trains, turn: [begin, finish] } = events[at]
    const after = books(at, s.shares), settled = glide((s.ride - begin) / (finish - begin))
    const b = G.mix(books(at - 1, s.shares), after, settled)
    const running = trains(s.shares).map(train => ({ ...train, t: glide(train.late ? s.ride * 2 - 1 : s.ride / (begin || 1)) })).filter(({ t }) => t > 0 && t < 1)
    return { at, b, after, said: settled < 1 ? whole(b) : b, moved: settled > 0, arrived: s.ride === 1, passing: at === resold, running }
  }
  const linesOf = ({ bar, lines }, b) => ({ ...lines, used: [[bar.x + here(b) * bar.px, bar.y + bar.high / 2], ...lines.used] })
  const pathOf = (lines, { on, back }) => G.path(back ? [...lines[on]].reverse() : lines[on])

  const tracks = ({ size }, lines, { at, moved, passing }) => [
    passing && G.track(lines.resale, { tone: 'fund', size }),
    ['used', 'guests', 'lenders', 'owners'].map(k => {
      const { tone, since } = lineOf[k], open = at > since || at === since && moved
      return G.track(lines[k], { tone, size, style: open ? 'open' : 'planned', back: k === 'used' ? 'zone' : 'ground' })
    }),
  ]
  const loadName = ({ tags, loads }, lines, w) => train => {
    const { on, back, load, t } = train, out = back ? 1 - t : t, tag = tags[on]
    const [shift, from, to] = tag ? [0, 0, 1] : loads[on]
    const pen = { size: 14, weight: 700, fade: G.clamp(Math.min(out - from, to - out) * 12, 0, 1) }
    if (tag) return G.text(...tag, load, pen)
    const spot = pathOf(lines, train).at(t), half = G.width(load, 14, 700) / 2 + 3
    return G.text(G.clamp(spot.x, half, w - half), spot.y + shift, load, { ...pen, at: 'middle', halo: true })
  }

  const outside = k => k.startsWith('beside')
  const spans = ({ bar, knob }, b) => {
    const [cash, all, theirs] = [b.cash, here(b), owners(b)].map(centi => centi * bar.px)
    const inner = [theirs, all], outer = [all + 8, bar.end - bar.x]
    return { till: [0, cash - knob], water: [cash + knob, all], owners: [0, theirs], owed: inner, beside: outer, owedStack: inner, besideStack: outer }
  }
  const wording = (set, b, k) => {
    const [from, to] = spans(set, b)[k], room = to - from - (outside(k) ? 4 : 14)
    return words(b)[k].findIndex(text => broad(text, set.label) <= room)
  }
  const title = (set, { after, said }) => {
    const { title: [x, y], zone: [left, , long], label } = set, all = cr(here(said)), till = cr(said.cash)
    const full = [`Aurora has ${all}, ${till} in the till`, `Aurora has ${all}, till ${till}`, `${all} in all, till ${till}`]
    return G.text(x, y, wording(set, after, 'till') < 0 ? full : `Aurora has ${all}`, { size: label, weight: 700, room: left + long - x - 12 })
  }
  const bars = (set, { b, after, said }) => {
    const { bar: { x, y, high, px }, label } = set
    const row = i => y + i * (high + 6), middle = i => row(i) + high / 2
    const [cash, all, theirs, debt] = [b.cash, here(b), owners(b), owed(b)].map(centi => centi * px)
    const made = Math.max(4, earned(b) * px)
    const name = (k, line, tone = 'ground') => {
      const text = words(said)[k][wording(set, after, k)], [from, to] = spans(set, b)[k], out = outside(k)
      return text && broad(text, label) <= to - from - (out ? 0 : 10)
        && G.text(x + (out ? from : (from + to) / 2), middle(line), text, { size: label, weight: 700, at: out ? 'start' : 'middle', mid: true, lead: 1.15, tone })
    }
    const debtName = set.debt.find(k => wording(set, after, k) >= 0)
    return [
      G.box(x, row(0), cash, high, { fill: 'ink' }), G.box(x + cash, row(0), all - cash, high, { fill: 'goods' }),
      G.box(x, row(1), theirs, high, { fill: 'fund' }),
      debt > 4 && G.box(x + theirs + 3.5, row(1) + 1.5, debt - 5, high - 3, { fill: 'ground', line: 'fund', size: 3 }),
      G.box(x, row(2), made, high, { fill: 'ink' }),
      name('till', 0), name('water', 0, 'on-goods'), name('owners', 1), debt > 4 && name(debtName, 1, 'ink'),
      G.text(x + made + 12, middle(2), `Net income ${cr(earned(said))}`, { size: 22, weight: 800, mid: true }),
    ]
  }
  const captions = ({ names, label, below }, { at, b, arrived, passing }, shares) => {
    const caption = (k, name, also) => {
      const [x, y, side] = names[k]
      return [G.text(x, y, name, { size: label, weight: 700, at: side, halo: true }), also && G.text(x, y + below, also, { size: label - 1, tone: 'soft', at: side, halo: true })]
    }
    return [
      caption('owners', 'Owners', `${shares - (passing ? lot : 0)} shares`), caption('lenders', 'Lenders'), caption('guests', 'Guests'),
      caption('used', 'Water used', (at > served || at === served && arrived) && cr(b.used)), passing && caption('buyer', 'New owner', `${arrived ? lot : 0} shares`),
    ]
  }

  G.figure('capital', {
    claim: 'Selling shares fills the till and earns nothing',
    rule: ['901', '902'],
    state: { at: 1, ride: 1, shares: 100 },
    draw(s, v) {
      const set = layout(v.w), now = scene(s), lines = linesOf(set, now.b), { bar } = set
      return {
        h: set.high,
        body: [
          G.group([
            G.zone(...set.zone),
            tracks(set, lines, now),
            now.running.map(train => G.train(pathOf(lines, train), train.t, { tone: lineOf[train.on].tone, long: 34, high: 18 })),
            title(set, now),
            bars(set, now),
            Object.entries(set.stops).filter(([k]) => k !== 'buyer' || now.passing).map(([, spot]) => G.stop(...spot, { r: 10 })),
            captions(set, now, s.shares),
            now.running.map(loadName(set, lines, v.w)),
          ]),
          G.knob(bar.x + now.b.cash * bar.px, bar.y + bar.high / 2, { r: set.knob, grab: 'till', label: 'Shares sold', now: s.shares, low: least, high: authorized }),
        ],
      }
    },
    enter: () => [0, 1].flatMap(ride),
    pick: { at: (now, to) => ride(to) },
    grab: { till: (now, p, _, v) => ({ shares: G.clamp(Math.round(p.began.shares + p.dx / layout(v.w).bar.px / 100), least, authorized) }) },
    nudge: { till: (now, { by }) => ({ shares: G.clamp(now.shares + by, least, authorized) }) },
    say: s => events[s.at].say(s.shares, books(s.at, s.shares)),
    sign: s => {
      const [word, value, note] = events[s.at].sign(s.shares, books(s.at, s.shares))
      return { state: 'holds', word, figure: cr(value), note }
    },
    controls: [{ kind: 'steps', key: 'at', label: 'Events', names: events.map(e => e.name) }],
    table: s => ({
      head: ['Credits', 'Came in', 'Still here', 'Gone', 'Liabilities', 'Net income'],
      rows: events.map((e, i) => [e.name, ...[cameIn, here, gone, owed, earned].map(f => amount(f(books(i, s.shares))))]),
    }),
  })
}
