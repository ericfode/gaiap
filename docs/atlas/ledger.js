globalThis.G ??= {}
{
  const G = globalThis.G
  const { sum } = G

  const titles = { job: 'Job', ships: 'Ships', out: 'Went out', back: 'Came back', lost: 'Lost ships,\u00a0cr', kept: 'Unsold goods' }
  const accounts = { before: 'Wallet before', after: 'Wallet after', bought: 'Ships bought', otherIn: 'Other money in', otherOut: 'Other money out' }
  const amounts = ['out', 'back', 'lost', 'kept']

  const lent = /\b(loans?|lent|borrow\w*|deposits?|donat\w*|gifts?|invest\w*|advances?|prepa\w*)\b/i
  const shared = /\b(tax\w*|rents?|fees?|interest|insurance|wages|upkeep|dues)\b/i
  const protects = /\b(escort\w*|guard\w*|defen[cs]e|defend\w*|patrol\w*|scout\w*|protect\w*|pickets?|sentry)\b/i
  const guarding = (job, guards) => guards[job.name] ?? (protects.test(job.name) && !job.back)
  const counted = job => job.lost > 0 && job.lost <= 2000 && Math.max(job.out ?? 0, job.back ?? 0) >= 50000
  const common = job => !job.ships && (job.ships === 0 || shared.test(job.name))
  const slight = 0.005

  const lay = jobs => {
    const flown = jobs.filter(job => job.ships && !job.guard), usual = low => {
      const alike = flown.filter(job => job.value < 0 === low), list = alike.length ? alike : flown
      return Math.abs(sum(list, job => Math.abs(job.value)) / (sum(list, job => job.ships) || 1))
    }
    const sized = jobs.map(job => {
      const each = usual(job.value < 0), units = job.ships || (each ? Math.max(0.5, Math.abs(job.value) / each) : 1)
      return { ...job, units, each: job.value / units, common: common(job) }
    })
    const rank = job => job.guard ? 4 : job.value < 0 ? job.ships ? 2 : 3 : job.ships ? 0 : 1
    let start = 0
    return sized.toSorted((a, b) => rank(a) - rank(b) || b.each - a.each || b.value - a.value).map((job, at) => {
      const bar = { ...job, at, start }
      start += job.units
      return bar
    })
  }

  const flips = (bars, gap) => {
    const flown = bars.filter(bar => bar.ships && !bar.guard).toSorted((a, b) => b.each - a.each), change = bar => gap / bar.ships
    if (flown.length < 2) return flown.length ? Math.abs(gap) >= Math.abs(flown[0].value) : true
    const [best, second] = flown, [next, last] = flown.slice(-2), others = (skip, test) => flown.some(bar => bar !== skip && test(bar))
    return gap < 0
      ? best.each + change(best) < second.each || others(last, bar => bar.each + change(bar) < last.each)
      : last.each + change(last) > next.each || others(best, bar => bar.each + change(bar) > best.each)
  }

  const swaps = value => {
    const whole = value % 100 === 0, digits = String(whole ? value / 100 : value)
    return [...digits].slice(1).flatMap((digit, i) => {
      const other = digits.slice(0, i) + digit + digits[i] + digits.slice(i + 2)
      return digit === digits[i] || other.startsWith('0') ? [] : Number(other) * (whole ? 100 : 1)
    })
  }

  const suspect = (jobs, wallet, gap) => {
    if (!gap) return []
    const entry = (job, key, was, side, once = true) => was ? [{ job, key, was, side, once }] : []
    const entries = [
      ...jobs.flatMap(job => [...entry(job.name, 'out', job.out, 1), ...entry(job.name, 'back', job.back, -1)]),
      ...entry('w', 'before', wallet.before, -1, false), ...entry('w', 'after', wallet.after, 1, false),
      ...entry('w', 'bought', wallet.bought, 1), ...entry('w', 'otherIn', wallet.otherIn, -1), ...entry('w', 'otherOut', wallet.otherOut, 1),
    ]
    const found = why => entries.flatMap(({ job, key, was, side, once }) => {
      const value = was - side * gap
      const fits = { swap: () => swaps(Math.abs(was)).includes(value), zero: () => value === was * 10 || value * 10 === was, side: () => once && value === -was, twice: () => once && value === 0, again: () => once && value === was * 2 }
      return fits[why]() ? [{ job, key, why, was, value }] : []
    })
    const lost = jobs.filter(job => job.lost && job.lost === -gap).map(job => ({ job: job.name, key: 'lost', why: 'replaced', was: wallet.bought ?? 0, value: (wallet.bought ?? 0) + job.lost }))
    const kept = jobs.filter(job => job.kept > 0 && job.kept === -gap).map(job => ({ job: job.name, key: 'out', why: 'goods', was: job.out, value: job.out + job.kept }))
    return [...found('swap'), ...lost, ...kept, ...found('zero'), ...found('side'), ...found('twice'), ...found('again')].slice(0, 2)
  }

  const question = (valued, wallet, shelf) => {
    const of = (kind, list) => list.map(job => ({ kind, job: job.name, value: job.value })), low = valued.filter(job => !job.guard).toSorted((a, b) => a.value - b.value)
    const paid = low.filter(job => job.out > 0 && !job.back && job.kept == null && !job.lost && !job.common)
    return [
      ...low.filter(job => job.kept == null && shelf[job.name] > 0).map(job => ({ kind: 'stock', job: job.name, value: shelf[job.name] })),
      ...of('loan', valued.filter(job => !job.ships && lent.test(job.name) && !shared.test(job.name))),
      ...of('goods', paid),
      ...of('unsold', low.filter(job => job.value < 0 && job.kept == null && !paid.includes(job) && !job.common)),
      ...(wallet.bought > 0 && valued.every(job => job.lost === 0) ? [{ kind: 'replaced', job: 'w', value: wallet.bought }] : []),
    ]
  }

  const bare = bar => bar ? bar.value + (bar.lost ?? 0) : 0
  const single = bar => bar?.ships ? bare(bar) / bar.ships : null
  const judge = (promise, then, bars) => {
    const now = Object.fromEntries(bars.map(bar => [bar.name, bar])), { from, to, ships } = promise, [giver, taker, left, came] = [then[from], then[to], now[from], now[to]]
    if (!giver?.ships || !taker?.ships) return null
    const stay = left ? left.ships : 0, sits = came ? came.ships : 0, moved = Math.max(0, Math.min(ships, giver.ships - (stay ?? 0), (sits ?? 0) - taker.ships))
    const pairs = bars.filter(bar => bar.ships && !bar.guard && then[bar.name]?.ships).map(bar => [single(then[bar.name]), single(bar)]), drift = ([before, after]) => (after - before) / Math.max(1, Math.abs(before))
    const others = pairs.length > 2 || pairs.length > 1 && !left, tide = others && pairs.every(pair => drift(pair) <= -0.1) ? 'down' : others && pairs.every(pair => drift(pair) >= 0.1) ? 'up' : ''
    return {
      ...promise, moved, stay, sits, tide, blank: stay === null ? from : sits === null ? to : '', change: bare(left) + bare(came) - bare(giver) - bare(taker), due: moved * (single(taker) - single(giver)),
      lost: [left, came].filter(bar => bar?.lost).map(bar => ({ name: bar.name, value: bar.lost })), before: [giver, taker].filter(bar => bar.lost).map(bar => bar.name), came: single(came), old: single(left) ?? single(giver),
    }
  }
  const lookBack = (last, bars) => {
    const then = last?.week ?? last
    if (!then?.bars) return null
    const eachs = Object.fromEntries(Object.values(then.bars).filter(bar => bar.ships).map(bar => [bar.name, bar.each])), { promise } = last
    return { eachs, total: then.says ?? then.earned ?? null, promise: promise ? judge(promise, then.bars, bars) : null }
  }

  const reckon = ({ jobs: given, wallet = {}, last = null, guards = {}, certain = false }) => {
    const jobs = given.map(job => counted(job) ? { ...job, lost: null } : job), numbered = given.filter(counted).map(job => ({ job: job.name, ships: job.lost / 100 }))
    const priced = jobs.filter(job => job.out !== null && job.back !== null)
    const empty = jobs.filter(job => !priced.includes(job)).map(job => ({ job: job.name, key: job.out === null ? 'out' : 'back' }))
    const told = priced.length > 0 && !empty.length
    const valued = priced.map(job => ({ ...job, guard: guarding(job, guards), value: job.back - job.out - (job.lost ?? 0) + (job.kept ?? 0) }))
    const total = key => sum(valued, job => job[key] ?? 0)
    const { before, after, bought = 0, otherIn = 0, otherOut = 0 } = wallet
    const moved = before == null || after == null ? null : after - before
    const own = moved === null ? null : moved - otherIn + otherOut + bought
    const earned = told ? total('value') : null
    const says = own === null ? null : own - total('lost') + total('kept')
    const gap = says === null || !told ? null : says - earned
    const crew = sum(jobs, job => job.ships ?? 0)

    const sorted = lay(valued), bars = Object.fromEntries(sorted.map(bar => [bar.name, bar])), units = sum(sorted, bar => bar.units)
    const past = lookBack(last, sorted)
    const eachs = sorted.map(bar => bar.each), reach = Math.max(...eachs.map(Math.abs), 1)
    const spare = gap ? Math.max(units * 0.06, Math.abs(gap) / reach) : 0
    const flat = !sorted.length && own !== null && crew > 0
    const mean = flat ? own / crew : (says ?? total('value')) / (units || 1)
    const now = [...eachs, mean, gap ? gap / spare : 0], most = 1.4 * Math.max(1, ...now.map(Math.abs))
    const high = [...now, ...sorted.map(bar => Math.max(-most, Math.min(most, past?.eachs[bar.name] ?? 0)))]

    const selling = sorted.filter(bar => !bar.guard), working = selling.filter(bar => !bar.common), [least, second] = (working.length ? working : selling).toSorted((a, b) => a.value - b.value), open = Math.abs(gap ?? 0)
    const flown = selling.filter(bar => bar.ships), weak = flown.toSorted((a, b) => a.each - b.each)[0] ?? least
    const unsure = sorted.filter(job => job.lost === null).map(job => job.name)
    const worst = least?.value < 0 ? least : weak, loss = Math.max(0, -(least?.value ?? 0))
    const minor = open < slight * (total('out') + total('back')), turns = loss ? second ? least.value + open >= second.value : open >= loss : flips(sorted, gap ?? 0)
    const first = !told || unsure.length ? null : { look: open && !minor && turns ? 'gap' : 'job', name: worst?.name ?? '', loss, minor: open > 0 && minor }
    const line = (id, name, value, always = false) => value === null || !always && !value ? [] : [{ id, name, value }]
    return {
      bars, blank: empty.map(one => one.job), empty, unsure, numbered, told, first, flat, mean, ships: crew, earned, says, gap: gap ?? 0, known: gap !== null, spare, units: flat ? crew : units,
      up: Math.max(0, ...high), down: Math.max(0, ...high.map(value => -value)),
      sums: Object.fromEntries(amounts.map(key => [key, total(key)])),
      chain: [
        ...line('wallet', moved < 0 ? 'The wallet fell' : moved ? 'The wallet rose' : 'The wallet stayed', moved, true),
        ...moved === null ? [] : [
          ...line('bought', bought < 0 ? 'Ships sold' : 'Ships bought', bought),
          ...line('lost', 'Ships lost', -total('lost')),
          ...line('other', otherOut > otherIn ? 'Money taken out, no cost' : 'Money put in, not earned', otherOut - otherIn),
          ...line('kept', total('kept') < 0 ? 'Goods used up' : 'Unsold goods', total('kept')),
          ...line('week', 'So the week brought', says, true),
        ],
        ...line('jobs', 'All jobs together', earned, true),
        ...line('gap', gap ? 'Nobody can explain' : 'They agree', gap, true),
      ],
      doubts: told && !certain ? question(sorted, wallet, last?.shelf ?? {}) : [],
      suspects: told ? suspect(sorted, wallet, gap ?? 0) : [],
      last: past, change: past?.total == null || !told ? null : (says ?? earned) - past.total,
    }
  }

  const trade = (week, from, to, ships) => {
    const [giver, taker] = [from, to].map(name => week.bars[name]), n = Math.min(ships, giver.ships)
    return { from, to, ships: n, each: taker.each, gain: n * (taker.each - giver.each) }
  }

  const plain = value => value == null ? '' : G.amount(value)
  const write = ({ jobs, wallet = {} }) => {
    const keys = ['job', 'ships', 'out', 'back', 'lost', ...(jobs.some(job => job.kept != null) ? ['kept'] : [])]
    return [
      keys.map(key => titles[key]),
      ...jobs.map(job => keys.map(key => key === 'job' ? job.job ?? job.name : key === 'ships' ? job.ships ?? '' : plain(job[key]))),
      ...Object.entries(accounts).filter(([key]) => wallet[key] != null).map(([key, title]) => [title, plain(wallet[key])]),
    ].map(line => line.join('\t')).join('\n')
  }

  G.ledger = { titles, accounts, amounts, reckon, trade, write, swaps, counted }
}
