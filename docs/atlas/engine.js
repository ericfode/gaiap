globalThis.G ??= {}
{
  const G = globalThis.G
  const sum = (items, pick = x => x) => items.reduce((all, item) => all + pick(item), 0)

  const books = () => ({
    cash: 0, restricted: 0, units: 0, basis: 0, debt: 0, contributions: 0, revenue: 0,
    costOfSales: 0, used: 0, fees: 0, openItems: 0, pendingIn: 0, pendingOut: 0,
  })
  const netAssets = b => b.cash + b.restricted + b.basis - b.debt
  const earnings = b => b.revenue - b.costOfSales - b.used - b.fees
  const unexplained = b => b.pendingIn - b.pendingOut
  const cameIn = b => b.contributions + b.debt + b.revenue + b.pendingIn
  const stillHere = b => b.cash + b.restricted + b.basis
  const gone = b => b.costOfSales + b.used + b.fees + b.pendingOut
  const release = (basis, stock, n) => stock ? Math.floor((Math.floor(stock / 2) + n * basis) / stock) : 0

  const steps = {
    capital: (b, { amount }) => ({ cash: b.cash + amount, contributions: b.contributions + amount }),
    loan: (b, { principal }) => ({ cash: b.cash + principal, debt: b.debt + principal }),
    restrictCash: (b, { amount }) => amount <= b.cash && { cash: b.cash - amount, restricted: b.restricted + amount },
    freeCash: (b, { amount }) => amount <= b.restricted && { cash: b.cash + amount, restricted: b.restricted - amount },
    buy: (b, { units, landed }) => units > 0 && landed <= b.cash && { cash: b.cash - landed, units: b.units + units, basis: b.basis + landed },
    sale: (b, { units, gross, fee }) => {
      if (!(units > 0 && units <= b.units && fee <= b.cash + gross)) return null
      const cost = release(b.basis, b.units, units)
      return { cash: b.cash + gross - fee, units: b.units - units, basis: b.basis - cost, revenue: b.revenue + gross, costOfSales: b.costOfSales + cost, fees: b.fees + fee }
    },
    service: (b, { units, collected }) => {
      if (!(units > 0 && units <= b.units)) return null
      const cost = release(b.basis, b.units, units)
      return { cash: b.cash + collected, units: b.units - units, basis: b.basis - cost, revenue: b.revenue + collected, used: b.used + cost }
    },
    unidentifiedIn: (b, { amount }) => amount > 0 && { cash: b.cash + amount, openItems: b.openItems + 1, pendingIn: b.pendingIn + amount },
    unidentifiedOut: (b, { amount }) => amount > 0 && amount <= b.cash && { cash: b.cash - amount, openItems: b.openItems + 1, pendingOut: b.pendingOut + amount },
    identifyRevenue: (b, { amount }) => amount > 0 && amount <= b.pendingIn && b.openItems > 0 && { openItems: b.openItems - 1, pendingIn: b.pendingIn - amount, revenue: b.revenue + amount },
  }
  const kind = event => Object.keys(event)[0]
  const post = (b, event) => {
    const change = steps[kind(event)](b, event[kind(event)])
    return change ? { ...b, ...change } : null
  }
  const run = (b, events) => events.reduce((now, event) => now && post(now, event), b)

  const moves = (before, event) => {
    const after = post(before, event)
    if (!after) return null
    const type = kind(event), e = event[type]
    const cost = before.basis - after.basis
    const credits = {
      capital: () => [['owners', 'cash', e.amount]],
      loan: () => [['lenders', 'cash', e.principal]],
      restrictCash: () => [['cash', 'locked', e.amount]],
      freeCash: () => [['locked', 'cash', e.amount]],
      buy: () => [['cash', 'stores', e.landed]],
      sale: () => [['customers', 'cash', e.gross], ['stores', 'sold', cost], ['cash', 'fees', e.fee]],
      service: () => [['customers', 'cash', e.collected], ['stores', 'used', cost]],
      unidentifiedIn: () => [['unknownIn', 'cash', e.amount]],
      unidentifiedOut: () => [['cash', 'unknownOut', e.amount]],
      identifyRevenue: () => [['customers', 'unknownIn', e.amount]],
    }[type]()
    const goods = {
      buy: () => [['sellers', 'stores', e.units]],
      sale: () => [['stores', 'buyers', e.units]],
      service: () => [['stores', 'used', e.units]],
    }[type]?.() ?? []
    const leg = ([from, to, amount]) => ({ from, to, amount })
    return { after, credits: credits.map(leg).filter(m => m.amount), goods: goods.map(leg) }
  }

  const sameKey = (a, b) => a.source === b.source && a.epoch === b.epoch && a.eventId === b.eventId
  const alike = (a, b) => JSON.stringify(a) === JSON.stringify(b)
  const find = (journal, key) => journal.find(entry => sameKey(entry.key, key))
  const resolves = (event, key) => event.identifyRevenue && sameKey(event.identifyRevenue.original, key)

  const admit = (journal, entry) => {
    const seen = find(journal, entry.key)
    if (seen) return seen.effective === entry.effective && alike(seen.event, entry.event)
      ? { journal, repeat: true }
      : { refused: 'This ticket was already used for something else' }
    if (!entry.key.source || !entry.key.eventId) return { refused: 'No ticket number' }
    if (entry.effective > entry.observed) return { refused: 'Seen before it happened' }
    if (entry.observed > entry.admitted) return { refused: 'Booked before it was seen' }
    if ((journal.at(-1)?.admitted ?? 0) > entry.admitted) return { refused: 'Booked out of order' }
    const claim = entry.event.identifyRevenue
    if (claim) {
      const root = find(journal, claim.original)
      if (!root) return { refused: 'It points at an entry that is not in the books' }
      if (root.event.unidentifiedIn?.amount !== claim.amount || !(claim.amount > 0)) return { refused: 'The amounts differ' }
      if (root.effective !== entry.effective) return { refused: 'It happened at another time' }
      if (claim.original.epoch !== entry.key.epoch) return { refused: 'It comes from another season' }
      if (journal.some(other => resolves(other.event, claim.original))) return { refused: 'That item is already explained' }
    }
    return { journal: [...journal, entry] }
  }

  const admitAll = entries => entries.reduce((journal, entry) => {
    const { journal: next, refused } = admit(journal, entry)
    if (refused) throw new Error(refused)
    return next
  }, [])

  const visible = (journal, cut) => journal.filter(e => e.effective <= cut.economic && e.admitted <= cut.knowledge)
  const close = (opening, journal, cut) =>
    run(opening, visible(journal, cut).map((e, i) => ({ e, i })).sort((a, b) => a.e.effective - b.e.effective || a.i - b.i).map(({ e }) => e.event))

  const summary = b => ({
    cash: b.cash, restricted: b.restricted, debt: b.debt, units: b.units, basis: b.basis, netAssets: netAssets(b),
    contributions: b.contributions, earnings: earnings(b), revenue: b.revenue, costOfSales: b.costOfSales, used: b.used, fees: b.fees,
    pendingIn: b.pendingIn, pendingOut: b.pendingOut, openItems: b.openItems,
    grossUnexplained: b.pendingIn + b.pendingOut, unexplained: unexplained(b),
  })

  const net = s => s.collections - s.recurring - s.replacement - s.mandatory - s.reserveIncrease
  const step = parts => ({ collections: 0, recurring: 0, replacement: 0, mandatory: 0, reserveIncrease: 0, support: 0, ...parts })
  const surplus = flows => sum(flows, net)
  const supported = flows => surplus(flows) + sum(flows, s => s.support)
  const lowPoint = flows => {
    let now = 0, low = 0
    for (const s of flows) low = Math.min(low, now += net(s))
    return low
  }
  const bridge = (free, flows) => Math.max(0, -free - lowPoint(flows))
  const selfFunding = (free, flows) => surplus(flows) >= 0 && bridge(free, flows) === 0

  const total = (claims, key) => sum(claims.filter(c => c.resource === key), c => c.units)
  const covers = (supply, n) => (supply.exactCount ?? supply.atLeast) ? n <= (supply.exactCount ?? supply.atLeast).quantity : false
  const rulesOut = (supply, n) => supply.exactCount ? supply.exactCount.quantity < n : false
  const nothing = verdict => ({ verdict, margin: null, interimGap: null })
  const assess = (limit, claims, free, flows) => {
    if (claims.some(c => rulesOut(limit(c.resource), total(claims, c.resource)))) return nothing('physicallyShort')
    if (!claims.every(c => covers(limit(c.resource), total(claims, c.resource))) || !flows) return nothing('unknown')
    return { verdict: selfFunding(free, flows) ? 'selfMaintaining' : 'drawsCapital', margin: surplus(flows), interimGap: bridge(free, flows) }
  }

  const fills = (depth, lots) => lots.map(lot => {
    const got = Math.min(depth, lot)
    depth -= got
    return got
  })

  const offered = offers => offers.complete ? { exactCount: { quantity: offers.delivered.length } } : { atLeast: { quantity: offers.delivered.length } }
  const costOf = (offers, n) => n <= offers.delivered.length ? sum(offers.delivered.slice(0, n)) : null
  const plan = (terms, extra) => {
    if (terms.required == null) return nothing('unknown')
    const limits = { supply: offered(terms.offers), serviceSlots: terms.slots }
    const needs = [terms.required, extra].flatMap(units => [{ resource: 'supply', units }, { resource: 'serviceSlots', units }])
    const cost = costOf(terms.offers, terms.required + extra)
    return assess(key => limits[key], needs, terms.free, cost == null ? null : [step({ collections: terms.receipts }), step({ replacement: cost })])
  }
  const station = terms => {
    const restore = plan(terms, 0), expand = plan(terms, 1)
    return { restore, expand, incrementFunded: restore.verdict === 'selfMaintaining' && expand.verdict === 'selfMaintaining' }
  }

  const deliver = ({ basis, price, freight }) => ({
    sellerCashChange: -freight, sellerClaim: price, sellerEarnings: price - basis - freight,
    buyerCashChange: 0, buyerDuty: price, buyerInventory: price, carrierReceipt: freight,
  })
  const settle = t => ({ ...t, sellerCashChange: t.sellerCashChange + t.sellerClaim, sellerClaim: 0, buyerCashChange: t.buyerCashChange - t.buyerDuty, buyerDuty: 0 })
  const consolidate = (basis, t) => {
    const cashChange = t.sellerCashChange + t.buyerCashChange
    const inventory = t.buyerInventory - t.sellerEarnings
    return { cashChange, inventory, earnings: cashChange + inventory - basis }
  }

  const answers = {
    ledger: ({ events, estimatedValue }) => {
      const result = run(books(), events)
      if (!result) throw new Error('Impossible posting')
      return { books: summary(result), estimatedValue }
    },
    journal: ({ entries, cutoffs }) => {
      const journal = admitAll(entries)
      return { uniqueEntries: journal.length, statements: cutoffs.map(cut => summary(close(books(), journal, cut))) }
    },
    station: ({ terms }) => station(terms),
    bid: ({ depth, price, lots }) => {
      const got = fills(depth, lots)
      return { fills: got, gross: sum(got) * price, unmatched: sum(lots) - sum(got) }
    },
    plan: ({ limits, claims, free, cash }) => {
      const report = assess(key => limits.find(l => l.resource === key)?.supply ?? 'unknown', claims, free, cash)
      return { report, includingSupport: report.margin == null ? null : supported(cash) }
    },
    freight: ({ terms }) => {
      const delivery = deliver(terms)
      return { delivery, payment: settle(delivery), ifConsolidated: consolidate(terms.basis, delivery) }
    },
    handoff: ({ lot, carrier }) => ({
      contract: { ...lot, custodian: carrier }, ownerUnits: lot.units, carrierOwnedUnits: lot.owner === carrier ? lot.units : 0,
    }),
    endAssignment: ({ job }) => ({ ...job, operator: null }),
  }
  const answer = request => answers[kind(request)](request[kind(request)])

  G.gaiap = {
    books, netAssets, earnings, unexplained, cameIn, stillHere, gone, release, post, run, moves, admit, admitAll, visible, close, summary,
    net, step, surplus, supported, lowPoint, bridge, selfFunding, assess, fills, costOf, plan, station, deliver, settle, consolidate, answer,
  }
}
