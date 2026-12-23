{
  const { G } = globalThis
  const { gaiap, cr, amount, count, word } = G

  const month = 30
  const records = { price: 1500, pilots: 24, owners: 10000, lender: 5000, seller: 10000, buyer: 6000, 'new buyer': 0 }
  const entry = (eventId, tick, event, more) => ({ key: { source: 'station', epoch: 1, eventId }, effective: tick, observed: tick, admitted: tick, event, ...more })
  const owners = entry(1, 1, { capital: { amount: 10000 } }, { party: 'owners' })
  const loan = entry(2, 2, { loan: { principal: 5000 } }, { party: 'lender' })
  const water = entry(3, 5, { buy: { units: 10, landed: 10000 } }, { party: 'seller' })
  const sale = entry(4, 12, { sale: { units: 4, gross: 6000, fee: 200 } }, { party: 'buyer', open: true })
  const used = entry(5, month, { service: { units: 2, collected: 0 } })
  const honest = [owners, loan, water, sale, used]
  const swap = (old, ...next) => honest.flatMap(e => e === old ? next : [e])

  const report = ({ entries = honest, pilots = records.pilots, kept = 0, hidden = 0 } = {}) => {
    const books = gaiap.close(gaiap.books(), entries, { economic: month, knowledge: month + 1 })
    return { entries, pilots, hidden, books: { ...books, cash: books.cash + kept } }
  }
  const truth = report()

  const tell = (n, unit) => unit === 'cr' ? cr(n) : count(n, unit)
  const bare = (n, unit) => unit === 'cr' ? amount(n) : G.num(n)
  const tickets = entries => entries.reduce((journal, e) => gaiap.admit(journal, e).journal ?? journal, []).length
  const paid = ({ capital, loan, buy, sale }) => capital?.amount ?? loan?.principal ?? buy?.landed ?? sale?.gross
  const told = (entries, party) => G.sum(entries.filter(e => e.party === party), e => paid(e.event))
  const named = entries => [...new Set(['owners', ...entries.map(e => e.party).filter(Boolean)])]
  const price = entries => {
    const { gross, units } = entries.find(e => e.open).event.sale
    return gross / units
  }
  const checks = [
    { name: 'The sums', brief: 'The\nsums', look: ({ books }) => [['came in, and held or gone', gaiap.cameIn(books), gaiap.stillHere(books) + gaiap.gone(books), 'cr']] },
    { name: 'Ticket numbers', brief: 'Ticket\nnumber', look: ({ entries }) => [['entries and tickets', entries.length, tickets(entries), 'ticket']] },
    { name: 'Public record', brief: 'Public\nrecord', look: r => [['price', price(r.entries), records.price, 'cr'], ['roster', r.pilots, records.pilots, 'pilot']] },
    { name: 'The other side', brief: 'Other\nside', look: ({ entries }) => named(entries).map(party => [party, told(entries, party), records[party], 'cr']) },
    { name: 'A count', brief: 'A\ncount', look: ({ books, hidden }) => [['till', books.cash, truth.books.cash - hidden, 'cr'], ['tank', books.units, truth.books.units, 'unit']] },
  ]
  const differs = ([, said, found]) => said !== found

  const result = ({ books }) => {
    const earned = gaiap.earnings(books)
    return `${earned < 0 ? 'Loss' : 'Profit'} ${cr(Math.abs(earned))}`
  }
  const lost = `In truth you lost ${cr(-gaiap.earnings(truth.books))}`
  const owed = `In truth you owe ${cr(truth.books.debt)}`
  const lies = [
    {
      k: 'erase', name: 'Erase the loan, keep its cash', cook: { entries: swap(loan), kept: 5000 }, shows: () => 'Owes nothing', real: owed,
      why: ({ books }) => `You rubbed out the loan and kept its ${cr(5000)} in the till. Now ${cr(gaiap.stillHere(books) + gaiap.gone(books))} is held or gone and only ${cr(gaiap.cameIn(books))} came in.`,
    },
    {
      k: 'twice', name: 'Book one sale twice', cook: { entries: [...honest, sale] }, shows: result, real: lost,
      why: () => `Both entries carry ticket ${sale.key.eventId}, and a ticket counts once. The buyer also paid only ${cr(records.buyer)}, and the tank still holds ${count(truth.books.units, 'unit')}.`,
    },
    {
      k: 'price', name: 'Raise the price of a sale', cook: { entries: swap(sale, { ...sale, event: { sale: { ...sale.event.sale, gross: 7200 } } }) }, shows: result, real: lost,
      why: ({ entries }) => `The public record shows ${count(sale.event.sale.units, 'unit')} at ${cr(records.price)}. You wrote ${cr(price(entries))}, so anyone who looks up the ticket sees the difference.`,
    },
    {
      k: 'pilots', name: 'Claim more pilots', cook: { pilots: 30 }, shows: ({ pilots }) => count(pilots, 'pilot'), real: `In truth you have ${count(records.pilots, 'pilot')}`,
      why: ({ pilots }) => `The public roster lists ${records.pilots} names and you claim ${pilots}. No money depends on it, so no other check looks there.`,
    },
    {
      k: 'owners', name: 'Call the owners’ money sales', shows: result, real: lost,
      cook: { entries: swap(owners, entry(1, 1, { unidentifiedIn: { amount: 10000 } }), entry(6, 1, { identifyRevenue: { original: owners.key, amount: 10000 } })) },
      why: () => `The cash is real and the sums add up. Only the owners can say that the ${cr(records.owners)} was their own money and never a sale.`,
    },
    {
      k: 'invent', name: 'Invent a private sale', shows: result, real: lost,
      cook: { entries: [...honest, entry(6, month, { sale: { units: 4, gross: 6000, fee: 0 } }, { party: 'new buyer' })] },
      why: () => `The sums add up, the ticket is new, and a private sale leaves no public record. The buyer you named paid nothing, and the tank still holds ${count(truth.books.units, 'unit')} of water.`,
    },
    {
      k: 'late', name: 'Date a cost next month', cook: { entries: swap(used, entry(5, month + 1, used.event)) }, shows: result, real: lost,
      why: ({ books }) => `Your own ships used ${count(used.event.service.units, 'unit')} on the last day and you dated it next month. The books say ${count(books.units, 'unit')} and the tank holds ${truth.books.units}.`,
    },
    {
      k: 'omit', name: 'Leave out the loan and its cash', cook: { entries: swap(loan), hidden: 5000 }, shows: () => 'Owes nothing', real: owed,
      why: ({ books }) => `You left out the loan and hid its ${cr(5000)}, so the books and the till both say ${cr(books.cash)}. Only the lender knows, and nothing in the books says to ask.`,
    },
  ].map(lie => {
    const cooked = report(lie.cook), found = checks.map(check => check.look(cooked)), rings = found.map(list => list.find(differs))
    return { ...lie, found, rings, stop: rings.findIndex(Boolean), shows: lie.shows(cooked), why: lie.why(cooked) }
  })
  const caught = lies.filter(lie => lie.stop >= 0)
  const chosen = now => lies.find(lie => lie.k === now.lie)

  const plan = ({ w }) => {
    const aside = w >= 1000, size = w < 1100 ? 14 : 15
    const start = aside ? 278 : 7, step = (w - start) / (w < 620 ? 6.4 : 6)
    const long = step >= 120, top = long ? 96 : 104, lane = aside ? 42 : 50
    return {
      w, aside, size, start, long, top, lane, thick: aside ? 28 : 18, tick: aside ? lane / 2 : 9, high: top + lane * lies.length,
      gate: i => Math.round(start + step * (i + 1)), rail: i => top + lane * i + (aside ? lane / 2 : 35),
    }
  }

  const heads = ({ w, long, top, gate }, lit) => {
    const style = { size: w < 500 ? 13 : 15, weight: 700 }, y = top - 34
    const note = (i, [, said, found, unit]) => G.text(gate(i), y + 20, `${tell(found, unit)}, not ${bare(said, unit)}`, { size: 14, at: 'middle', tone: 'short' })
    return [
      G.text(0, y, long ? 'Pick a lie' : 'Pick\na lie', { ...style, tone: 'soft' }),
      checks.map(({ name, brief }, i) => [
        G.text(gate(i), y, long ? name : brief, { ...style, at: 'middle', tone: lit?.rings[i] ? 'short' : 'ink' }),
        long && lit?.rings[i] && note(i, lit.rings[i]),
      ]),
      G.text(w, long ? y : y + style.size * 1.25, 'Nobody', { ...style, at: 'end' }),
    ]
  }

  const ride = (lie, gone, on, set, y) => {
    const { aside, start, thick, size } = set, label = on && aside, wide = label ? G.width(lie.shows, size, 700) + 18 : 28
    const reach = start + 12 + wide + gone * (set.w - start - 12 - wide)
    const front = lie.stop < 0 ? reach : Math.min(reach, set.gate(lie.stop) - 5)
    return [
      front - wide > start + 13 && G.track([[start + 12, y], [front - wide, y]], { style: 'hidden', tone: 'ink', back: on ? 'zone' : 'ground' }),
      lie.rings.map((ring, i) => ring && reach >= set.gate(i) - 5 && G.rule(set.gate(i), y - thick / 2, set.gate(i), y + thick / 2, { tone: 'short', size: 6, cap: 'round' })),
      G.box(front - wide, y - thick / 2, wide, thick, { r: 4, fill: 'ink' }),
      label && G.text(front - wide / 2, y, lie.shows, { size, weight: 700, at: 'middle', mid: true, tone: 'ground' }),
    ]
  }

  const row = (lie, i, gone, now, set) => {
    const { aside, start, w, lane, tick } = set
    const y = set.rail(i), high = set.top + lane * i, on = now.lie === lie.k
    return G.group([
      G.box(-8, high, w + 16, lane, { r: 4, fill: on ? 'zone' : 'transparent' }),
      checks.map((_, j) => G.rule(set.gate(j), y - tick, set.gate(j), y + tick, { size: 2 })),
      G.text(0, aside ? y : high + 17, lie.name, { size: aside ? 17 : 15, weight: 600, mid: aside }),
      !aside && on && gone > 0 && G.text(w, high + 17, lie.shows, { weight: 700, at: 'end' }),
      gone > 0 && ride(lie, gone, on, set, y),
      G.dot(start, y, 5.5, { fill: on ? 'ink' : 'ground', line: 'ink' }),
    ], { k: lie.k, tap: `lie:${lie.k}`, label: `${lie.name}${on && gone > 0 ? `, ${lie.shows}` : ''}` })
  }

  const none = lies.map(() => 0), all = lies.map(() => 1)
  const glide = t => t * t * (3 - 2 * t)
  const race = [{ set: { ran: none }, ms: 0 }, { set: { ran: all }, ms: 3400, ease: glide }]

  G.figure('cook', {
    claim: 'Try to cheat and see who notices',
    rule: ['201', '203', '1102', '904'],
    state: { lie: 'omit', ran: all },
    draw(s, v) {
      const set = plan(v)
      return {
        h: set.high,
        body: [
          G.text(0, 18, `The truth: you lost ${cr(-gaiap.earnings(truth.books))}, you owe ${cr(truth.books.debt)},${set.w < 500 ? '\n' : ' '}and you have ${count(truth.pilots, 'pilot')}`, { size: 17, weight: 700 }),
          G.group(heads(set, chosen(v.now))),
          lies.map((lie, i) => row(lie, i, s.ran[i], v.now, set)),
        ],
      }
    },
    say: now => {
      const inside = caught.filter(lie => lie.stop < 2).length
      return chosen(now)?.why ?? `The books alone give away ${word(inside)} of the ${word(lies.length)} lies. ${G.capital(word(caught.length - inside))} more are noticed only from outside, and ${word(lies.length - caught.length)} gets past everyone.`
    },
    sign: now => {
      const lie = chosen(now)
      if (!lie) return { state: 'refused', word: 'Noticed', figure: `${caught.length} of ${lies.length}`, note: 'One lie gets past every check.' }
      const loud = lie.rings.filter(Boolean).length
      return { state: loud ? 'refused' : 'unknown', word: 'Noticed by', figure: loud ? `${loud} of ${checks.length}` : 'nobody', note: `${lie.real}.` }
    },
    controls: [{ kind: 'press', name: 'all', label: `Try all ${word(lies.length)}` }],
    tap: {
      lie: (now, k) => {
        const at = x => now.ran.map((old, i) => lies[i].k === k ? x : old)
        return [{ set: { lie: k, ran: at(0) }, ms: 0 }, { set: { ran: at(1) }, ms: 1800, ease: glide }]
      },
    },
    press: { all: () => [{ set: { lie: '' }, ms: 0 }, ...race] },
    enter: () => race,
    table: now => {
      const lie = chosen(now)
      return lie
        ? {
            head: ['Check', 'Your report', 'What it finds', ''],
            rows: checks.flatMap(({ name }, i) => lie.found[i].map(line => {
              const [what, said, found, unit] = line
              return [`${name}: ${what}`, tell(said, unit), tell(found, unit), differs(line) ? 'Rings' : 'Silent']
            })),
          }
        : { head: ['Lie', 'You write', 'Noticed by'], rows: lies.map(({ name, shows, rings }) => [name, shows, checks.filter((_, i) => rings[i]).map(check => check.name).join(', ') || 'Nobody']) }
    },
  })
}
