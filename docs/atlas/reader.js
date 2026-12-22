globalThis.G ??= {}
{
  const { G } = globalThis
  const { range, sum } = G
  const { titles, accounts, amounts } = G.ledger

  const roles = [['job', 'Job'], ['pilot', 'Pilot'], ['ships', 'Ships'], ['out', 'Went out'], ['back', 'Came back'], ['amount', 'In or out'], ['lost', 'Ships lost'], ['kept', 'Goods kept'], ['day', 'Day'], ['', 'Left out']]
  const words = {
    job: ['job', 'jobs', 'job name', 'work', 'route', 'activity', 'mission', 'task', 'operation', 'assignment', 'contract', 'order', 'trip', 'type', 'category', 'what', 'description', 'item', 'reason', 'name'],
    ships: ['ships', 'pilots', 'members', 'crew', 'crew size', 'crews', 'captains', 'players', 'people', 'hulls', 'ship count', 'pilot count', 'number of ships', 'number of pilots', 'no of ships', 'no of pilots', 'ships used', 'ships flown'],
    pilot: ['pilot', 'pilot name', 'member', 'captain', 'player', 'who', 'ship', 'ship name', 'crew member', 'user', 'flown by'],
    out: ['went out', 'out', 'money out', 'credits out', 'spent', 'spend', 'spending', 'cost', 'costs', 'expense', 'expenses', 'paid', 'bought', 'outgoing', 'outgoings', 'purchases', 'goods bought', 'fuel', 'fuel cost', 'fuel costs', 'repair', 'repairs', 'repair costs', 'toll', 'tolls', 'ammo', 'ammunition', 'fees', 'fee', 'docking', 'docking fees', 'supplies', 'materials', 'inputs', 'tax', 'taxes', 'rent', 'wages', 'interest', 'debit'],
    back: ['came back', 'back', 'money back', 'money in', 'credits in', 'in', 'income', 'revenue', 'revenues', 'earned', 'earnings', 'sales', 'sold', 'goods sold', 'received', 'gross', 'payout', 'payouts', 'reward', 'rewards', 'bounty', 'bounties', 'bonus', 'takings', 'incoming', 'credit'],
    lost: ['ships lost', 'lost ships', 'lost', 'loss', 'losses', 'ship loss', 'ship losses', 'hull loss', 'hull losses', 'hulls lost', 'lost hulls', 'wrecked'],
    kept: ['goods kept', 'kept', 'goods left', 'stock change', 'stock', 'inventory', 'unsold', 'unsold goods', 'goods unsold', 'in store', 'in storage', 'stored', 'left over', 'leftover'],
    day: ['date', 'day', 'days', 'time', 'when', 'timestamp'],
    amount: ['amount', 'net', 'net profit', 'profit', 'profit loss', 'result', 'change', 'margin', 'credits', 'cr', 'value', 'balance'],
    none: ['comment', 'comments', 'note', 'notes', 'share', 'percent', 'percentage', 'id', 'status', 'link', 'system', 'station', 'place', 'location', 'from', 'to', 'region', 'trips', 'runs', 'hours', 'units', 'quantity', 'qty', 'price', 'average', 'per ship', 'each', 'rank', 'no', 'number', 'line', 'total'],
  }
  const readings = {
    before: ['wallet before', 'wallet at start', 'wallet at the start', 'wallet start', 'treasury before', 'treasury at start', 'balance before', 'start balance', 'starting balance', 'opening balance', 'opening', 'credits before'],
    after: ['wallet after', 'wallet at end', 'wallet at the end', 'wallet end', 'wallet now', 'treasury after', 'treasury at end', 'treasury now', 'balance after', 'end balance', 'ending balance', 'closing balance', 'closing', 'credits after'],
    bought: ['ships bought', 'bought ships', 'new ships', 'ships purchased'],
    otherIn: ['other money in', 'other in', 'loans in', 'loans taken'],
    otherOut: ['other money out', 'other out', 'loans paid back', 'loans out'],
  }
  const outside = {
    bought: ['new ship', 'new ships', 'ship bought', 'ships bought', 'bought ship', 'bought ships', 'ship purchase', 'ship purchases', 'replacement ship'],
    loan: ['loan', 'loans', 'loan taken', 'loan in', 'loan repaid', 'loan paid back', 'loan repayment', 'loan out'],
  }
  const running = ['balance', 'running balance', 'new balance', 'wallet', 'treasury', 'purse']
  const totals = ['total', 'totals', 'grand total', 'subtotal', 'sub total', 'sum', 'sums', 'all jobs', 'all jobs together', 'week total', 'total week', 'overall', 'all']
  const nobody = 'No job named'

  const plain = text => String(text).toLowerCase().replace(/\(.*?\)|\[.*?\]/g, ' ').replace(/[^a-z ]/g, ' ').replace(/\s+/g, ' ').trim()
  const forms = text => {
    const bare = plain(text)
    return [bare, bare.replace(/^(total|all|sum of|the|my|our) /, '').replace(/ (total|in credits|in cr|credits|cr|value)$/, '')]
  }
  const index = names => new Map(Object.entries(names).flatMap(([key, list]) => list.map(word => [word, key])).toReversed())
  const [heading, account, beside] = [words, readings, outside].map(index)
  const keyOf = (names, text) => forms(text).map(form => names.get(form)).find(Boolean)

  const nothing = /^([-\u2010-\u2015\u2212]+|none|nil|no|nothing|zero)$/i
  const unknown = /^(\?+|n\/?a|tbd|\.{2,}|\u2026)$/i
  const tidy = text => String(text).replace(/\s/g, '').replace(/(credits?|cr)\.?$/i, '').replace(/^[~\u2248]/, '').replace(/^\((.+)\)$/, '-$1').replace(/^[\u2212\u2013\u2014]/, '-')
  const money = text => {
    if (nothing.test(String(text).trim())) return 0
    const bare = tidy(text)
    const short = bare.match(/^([+-]?)(\d+)(?:[.,](\d{1,6}))?(k|mil|m)$/i)
    const long = bare.match(/^([+-]?)([1-9]\d{0,2}(?:[.,'\u2019]\d{3})+|\d+)(?:[.,](\d{1,2}))?$/)
    const [, sign, whole, part = '', unit = ''] = short ?? long ?? []
    if (!whole) return null
    const value = Math.round(Number(`${whole.replace(/\D/g, '')}.${part || 0}`) * ({ k: 1e3, m: 1e6 }[unit.toLowerCase()[0]] ?? 1) * 100)
    return sign === '-' && value ? -value : value
  }
  const count = text => {
    const bare = String(text).trim()
    if (nothing.test(bare)) return 0
    const [, whole, part = ''] = bare.replace(/\s*(ships?|pilots?|x)$/i, '').replace(/\s/g, '').match(/^([1-9]\d{0,2}(?:[.,'\u2019]\d{3})+|\d+)(?:[.,](\d{1,2}))?$/) ?? []
    return whole ? Number(`${whole.replace(/\D/g, '')}.${part || 0}`) : null
  }
  const readers = { ships: count, out: money, back: money, lost: money, kept: money, amount: money }

  const cell = (key, text) => {
    const bare = String(text ?? '').trim()
    if (!bare || key === 'job') return { value: bare || null }
    if (unknown.test(bare)) return { value: null }
    const value = readers[key](bare)
    if (value === null) return { value: null, wrong: `\u201c${bare}\u201d is not a number` }
    if (key === 'back' && value < 0) return { value: null, wrong: 'Money that left belongs under Went out' }
    return { value: key === 'kept' ? value : Math.abs(value) }
  }

  const hundredth = value => Math.round(value * 100) / 100
  const gather = rows => {
    const jobs = new Map(), flown = new Map(), notes = []
    for (const row of rows) {
      const name = row.job || nobody, key = name.toLowerCase()
      const job = jobs.get(key) ?? { name, lines: 0, ships: [], days: false, crew: new Set(), out: null, back: null, lost: null, kept: null, open: new Set() }
      jobs.set(key, job)
      job.lines++
      for (const part of amounts) if (row[part] != null) job[part] = (job[part] ?? 0) + row[part]
      for (const part of row.open ?? []) job.open.add(part)
      if (row.day) job.days = true
      if (row.ships != null) job.ships.push(row.ships)
      for (const pilot of (row.pilot ?? '').split(/\s*[,&+/]\s*|\s+and\s+/i).filter(Boolean)) {
        const who = pilot.toLowerCase()
        job.crew.add(who)
        flown.set(who, (flown.get(who) ?? new Map([['', pilot]])).set(key, true))
      }
    }
    const shares = who => flown.get(who).size - 1
    const ships = job => {
      if (!job.ships.length) return job.crew.size ? hundredth(sum([...job.crew], who => 1 / shares(who))) : null
      const all = job.days ? Math.max(...job.ships) : hundredth(sum(job.ships))
      if (job.ships.length > 1) notes.push(job.days ? `${job.name} stands on several days, so its largest number of ships counts: ${all}.` : `${job.name} stands on ${G.word(job.ships.length)} lines, so their ships were added up: ${all}.`)
      return all
    }
    const list = [...jobs.values()].map(job => ({ name: job.name, ships: job.open.has('ships') ? null : ships(job), ...Object.fromEntries(amounts.map(part => [part, job.open.has(part) ? null : job[part]])) }))
    const split = [...flown.values()].filter(work => work.size > 2)
    if (split.length && list.some(job => job.ships % 1)) notes.push(split.length > 1 ? `${G.capital(G.word(split.length))} pilots flew several jobs and count as part of a ship on each.` : `${split[0].get('')} flew ${G.word(split[0].size - 1)} jobs and counts as part of a ship on each.`)
    return { jobs: list, notes, problems: [] }
  }

  const bare = text => text.trim().replace(/^[*_`]+|[*_`]+$/g, '')
  const quoted = mark => line => {
    const cells = ['']
    let inside = false
    for (const letter of line) {
      if (letter === '"') inside = !inside
      else if (letter === mark && !inside) cells.push('')
      else cells[cells.length - 1] += letter
    }
    return cells.map(bare)
  }
  const spaced = line => line.includes('"') ? quoted(',')(line) : line.trim().split(/,\s+/).map(bare)
  const splits = [quoted('\t'), quoted(';'), quoted('|'), spaced, quoted(','), line => line.trim().split(/\s{2,}/).map(bare)]
  const [byTab, , , bySpacedComma, byComma, byGaps] = splits
  const linesOf = text => text.replace(/^\ufeff/, '').replace(/[\u2502\u2503]/g, '|').split(/\r?\n/).map((line, i) => ({ line: line.replace(/^\s*\|(.*?)\|?\s*$/, '$1'), at: i + 1 })).filter(({ line }) => /[^\s|:+=\u2500-\u257f-]/.test(line))
  const cells = text => linesOf(text).map(({ line }) => byTab(line))

  const isNumber = text => /\d/.test(text) && money(text) !== null
  const isDay = text => /^(\d{1,4}[-/]\d{1,2}([-/]\d{1,4})?|(mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?|\d{1,2}\.? ?(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*|(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]* \d{1,2})(,? .*)?$/i.test(text)
  const known = parts => parts.some(isNumber) || parts.some(text => text.length > 32) ? 0 : parts.filter(text => keyOf(heading, text)).length

  const headed = lines => {
    const found = splits.flatMap((split, order) => lines.map(({ line }, start) => {
      const names = split(line), score = names.length > 1 ? known(names) : 0
      return { split, order, start, names, score, below: score > 1 ? lines.slice(start + 1).filter(one => split(one.line).length === names.length).length : 0 }
    })).filter(({ score }) => score > 1)
    return found.toSorted((a, b) => b.score - a.score || b.below - a.below || a.order - b.order || a.start - b.start)[0] ?? null
  }
  const headless = lines => {
    const found = splits.map((split, order) => {
      const rows = lines.map(({ line }) => split(line)).filter(parts => parts.length > 1 && parts.some(isNumber)), widths = Map.groupBy(rows, parts => parts.length)
      const [width, same] = [...widths].toSorted(([a, x], [b, y]) => y.length - x.length || b - a)[0] ?? [0, []]
      return { split, order, width, same }
    }).filter(({ width }) => width > 1)
    const best = found.toSorted((a, b) => b.same.length - a.same.length || a.order - b.order)[0]
    if (!best || !best.same.some(parts => parts.some(text => text && !isNumber(text) && !nothing.test(text)))) return null
    const { split, width, same } = best, first = lines.findIndex(({ line }) => split(line).length === width && split(line).some(Boolean)), names = split(lines[first].line)
    const contrast = !names.some(isNumber) && names.every(text => text.length <= 32) && names.filter((text, i) => text && same.filter(parts => isNumber(parts[i])).length * 2 >= same.length).length > 0
    return contrast ? { split, start: first, names } : { split, start: -1, names: range(width).map(() => '') }
  }

  const kindOf = (rows, i) => {
    const texts = rows.map(parts => parts[i]).filter(text => text && !nothing.test(text) && !unknown.test(text)), numbers = texts.filter(isNumber)
    return { numbers: numbers.length, number: !texts.length || numbers.length * 2 >= texts.length, whole: numbers.length > 0 && numbers.every(text => count(text) !== null && count(text) % 1 === 0 && count(text) <= 500), day: texts.length > 0 && texts.every(isDay) }
  }
  const guess = (names, rows, notes) => {
    const all = range(names.length), kinds = all.map(i => kindOf(rows, i)), meant = names.map(name => keyOf(heading, name) ?? ''), role = names.map(() => '')
    if (!names.some(Boolean)) {
      all.filter(i => kinds[i].day).forEach(i => { role[i] = 'day' })
      const texts = all.filter(i => !role[i] && !kinds[i].number), numbers = all.filter(i => !role[i] && kinds[i].number)
      const order = texts.length === 2 && [3, 4].includes(numbers.length) ? ['out', 'back', 'lost', 'kept'] : texts.length === 1 && [4, 5].includes(numbers.length) && kinds[numbers[0]].whole ? ['ships', 'out', 'back', 'lost', 'kept'] : []
      if (texts.length) role[texts.at(-1)] = 'job'
      if (texts.length === 2) role[texts[0]] = 'pilot'
      order.slice(0, numbers.length).forEach((key, n) => { role[numbers[n]] = key })
      return { role, sure: order.length > 0 }
    }
    const texts = all.filter(i => !kinds[i].number || !kinds[i].numbers && meant[i] === 'job')
    const calls = (word, i) => meant[i] === 'job' && forms(names[i]).includes(word)
    const named = [...words.job.map(word => texts.find(i => calls(word, i))), ...words.job.slice(0, 12).map(word => all.find(i => calls(word, i)))].find(i => i !== undefined)
    const pilot = texts.find(i => meant[i] === 'pilot' || meant[i] === 'ships'), other = texts.filter(i => !meant[i])
    const job = named ?? (names[0] === '' && texts.includes(0) ? 0 : pilot === undefined ? other[0] : other.length === 1 ? other[0] : pilot)
    if (job !== undefined) role[job] = 'job'
    if (job !== undefined && job === pilot) notes.push('No column names the job, so every pilot has a line of their own.')
    for (const i of all.filter(i => i !== job)) {
      const { number } = kinds[i], key = meant[i]
      if (key === 'day') role[i] = 'day'
      else if (!number && (key === 'pilot' || key === 'ships' || forms(names[i]).includes('name'))) role[i] = role.includes('pilot') ? '' : 'pilot'
      else if (number && (key === 'ships' || key === 'pilot')) role[i] = role.includes('ships') ? '' : 'ships'
      else if (number && ['out', 'back', 'lost', 'kept'].includes(key)) role[i] = key
    }
    if (!role.includes('out') && !role.includes('back')) {
      const net = words.amount.map(word => all.find(i => !role[i] && kinds[i].number && meant[i] === 'amount' && forms(names[i]).includes(word))).find(i => i !== undefined)
      if (net !== undefined) role[net] = 'amount'
    }
    for (const key of ['out', 'back', 'lost']) {
      const same = all.filter(i => role[i] === key), value = (parts, i) => Math.abs(money(parts[i] || '-') ?? 0)
      const whole = same.length > 1 && rows.length > 1 && same.toReversed().find(i => rows.every(parts => value(parts, i) === sum(same.filter(j => j !== i), j => value(parts, j))) && rows.some(parts => value(parts, i)))
      if (whole === false || whole === undefined) continue
      role[whole] = ''
      notes.push(`\u201c${names[whole]}\u201d repeats the columns beside it, so it was left out.`)
    }
    return { role, sure: named !== undefined || other.length < 2 }
  }

  const reading = (line, parts) => {
    const [, label, rest] = line.trim().match(/^([^:=,;|\t\d]{4,40})[:=,;|\s]+([^a-z]*\d.*|-)$/i) ?? [], whole = rest !== undefined && !/[\t;|]/.test(rest) && money(rest) !== null && keyOf(account, label)
    const filled = parts.filter(Boolean), key = whole || !/\d/.test(filled[0]) && filled.slice(1).filter(isNumber).length < 2 && keyOf(account, filled[0] ?? '')
    return key ? { key, text: whole ? rest : filled[1] ?? '' } : null
  }

  const counts = ['ships', 'out', 'back', 'amount', 'lost', 'kept']
  const tally = width => ({ lines: 0, sums: range(width).map(() => 0) })
  const grow = (count, values) => {
    count.lines++
    values.forEach((value, i) => { count.sums[i] += value ?? 0 })
  }
  const adds = ({ lines, sums }, values, role) => {
    const said = range(role.length).filter(i => counts.includes(role[i]) && values[i])
    return { lines, right: said.filter(i => sums[i] === values[i]).length, wrong: said.filter(i => role[i] !== 'ships' && sums[i] !== values[i]).map(i => ({ said: values[i], sum: sums[i] })) }
  }

  const follow = (names, kept, role) => {
    const paid = role.indexOf('amount'), left = range(names.length).find(i => !role[i] && forms(names[i]).some(form => running.includes(form)))
    const steps = kept.map(({ at, parts }) => ({ at, paid: money(parts[paid] ?? ''), left: money(parts[left] ?? '') }))
    if (left === undefined || steps.length < 2 || steps.some(step => step.paid === null || step.left === null)) return {}
    const jumps = list => list.slice(1).map((step, i) => ({ from: list[i], step, off: step.left - list[i].left - step.paid })).filter(({ off }) => off)
    const [run, holes] = [steps, steps.toReversed()].map(list => [list, jumps(list)]).toSorted(([, a], [, b]) => a.length - b.length)[0]
    if (holes.length * 3 > steps.length) return {}
    const name = `\u201c${names[left]}\u201d`, [hole] = holes, ends = { before: run[0].left - run[0].paid, after: run.at(-1).left }
    return { ends, note: hole ? `Between line ${Math.min(hole.from.at, hole.step.at)} and line ${Math.max(hole.from.at, hole.step.at)} ${name} moves by ${G.amount(hole.off, { sign: true })} that no line explains.` : `The wallet before and after comes from ${name}.` }
  }

  const named = /^([^:,;|\t\d]{2,24}): +(?=[^\d\s])/gm
  const read = (text, chosen) => {
    const plainly = take(text, chosen), spoken = plainly?.asks && !plainly.columns.some(({ name }) => name) && text.replace(named, '$1, ')
    const again = spoken && spoken !== text ? take(spoken, chosen) : null
    return again && !again.asks ? again : plainly
  }

  const take = (text, chosen) => {
    const lines = linesOf(text), found = headed(lines) ?? headless(lines)
    if (!found) return null
    const { split, start, names } = found, width = names.length, comma = split === bySpacedComma || split === byComma
    const fit = line => {
      const parts = split(line), other = comma && parts.length !== width ? (split === byComma ? bySpacedComma : byComma)(line) : parts
      return other.length === width ? other : parts
    }
    const notes = [], problems = [], left = [], wallet = {}, purse = [], body = []
    lines.forEach(({ line, at }, i) => {
      const parts = fit(line), entry = reading(line, parts)
      if (entry) return purse.push({ ...entry, at })
      if (i === start || known(parts) > 1 && known(parts) * 2 > parts.length || i > start && start >= 0 && parts.length === width && parts.every((text, n) => plain(text) === plain(names[n]) && !isNumber(text))) return
      if (i < start) {
        if (parts.length === width && parts.some(isNumber) && !/^for example/i.test(line.trim())) left.push({ line: at, text: line.trim(), why: 'stands above the first line' })
        return
      }
      if (parts.filter(Boolean).length < 2 && !(parts.length === width && parts.some(Boolean))) return left.push({ line: at, text: line.trim(), why: 'holds no numbers' })
      if (parts.length > width || parts.length < width && split === byGaps) return problems.push({ line: at, name: parts[0], key: '', text: line.trim(), why: `Line ${at} has ${parts.length} cells, the ${start < 0 ? 'other lines have' : 'first line has'} ${width}` })
      body.push({ at, line, cut: parts.length < width, parts: [...parts, ...range(width - parts.length).map(() => '')] })
    })
    const long = body.filter(({ cut }) => !cut).map(({ parts }) => parts), solid = range(width).map(i => long.length && !kindOf(long, i).number)
    const shifted = ({ cut, parts }) => cut && parts.some((text, i) => solid[i] && isNumber(text))
    for (const { at, parts } of body.filter(shifted)) problems.push({ line: at, name: parts[0], key: '', text: parts.filter(Boolean).join(', '), why: `Line ${at} is short, and its numbers stand under the wrong heading` })
    body.splice(0, body.length, ...body.filter(one => !shifted(one)))
    const short = body.filter(({ cut }) => cut).length
    const rows = body.map(({ parts }) => parts), { role, sure } = chosen ? { role: range(width).map(i => chosen[i] ?? ''), sure: true } : guess(names, rows, notes)
    const at = key => role.indexOf(key), has = key => role.includes(key), spots = key => range(width).filter(i => role[i] === key)
    if (short) notes.push(`${G.capital(G.count(short, 'line'))} ${short > 1 ? 'were' : 'was'} shorter than the first one. What is missing at the end counts as empty.`)

    const kept = [], ever = tally(width)
    let since = tally(width)
    for (const one of body) {
      const { parts } = one, spoken = parts.find(text => totals.includes(plain(text))) ?? parts.find((text, i) => text && !isNumber(text) && role[i] !== 'day') ?? '', label = plain(spoken)
      const values = parts.map(text => isNumber(text) ? money(text) : 0), above = [since, ever].map(count => adds(count, values, role)).toSorted((a, b) => b.right - a.right)[0]
      const worded = totals.includes(label), equal = above.lines > 1 && !above.wrong.length && above.right >= (label ? 2 : 1)
      if (label === 'unexplained') left.push({ line: one.at, text: one.line.trim(), why: 'is not a job' })
      else if (worded || equal) {
        const off = worded && above.lines > 0 && above.wrong[0]
        left.push({ line: one.at, text: spoken || one.line.trim(), why: off ? `is a total of ${G.amount(off.said)}, but the lines above add up to ${G.amount(off.sum)}` : 'adds up the lines above' })
        since = tally(width)
      } else {
        kept.push(one)
        for (const count of [since, ever]) grow(count, values)
      }
    }

    const column = i => kept.map(({ parts }) => money(parts[i] || '-') ?? 0), signs = spots('out').map(i => [i, column(i)])
    const mixed = new Set(signs.filter(([, list]) => list.some(value => value < 0) && list.some(value => value > 0)).map(([i]) => i))
    const minus = signs.some(([i, list]) => !mixed.has(i) && list.some(value => value < 0))
    const losses = spots('lost').flatMap(column).filter(Boolean), few = losses.length > 0 && losses.every(value => Math.abs(value) <= 2000) && [...spots('out'), ...spots('back'), ...spots('amount')].flatMap(column).some(value => Math.abs(value) >= 50000)
    const told = spots('lost').some(i => kept.some(({ parts }) => parts[i]))
    const counted = kept.map(({ at: line, parts }) => {
      const job = parts[at('job')] ?? '', name = job || nobody, row = { job, pilot: has('pilot') ? parts[at('pilot')] : '', day: has('day'), ships: null, out: null, back: null, lost: null, kept: null, open: [] }
      const add = (key, value) => { row[key] = (row[key] ?? 0) + value }
      range(width).forEach(i => {
        const key = role[i], text = parts[i]
        if (!(key in readers) || !text || unknown.test(text)) return
        const value = readers[key](text)
        if (value === null) {
          row.open.push(...key === 'amount' ? ['out', 'back'] : [key])
          return problems.push({ line, name, key, text, why: `Line ${line}, ${titles[key] ?? 'Amount'}: \u201c${text}\u201d is not a number` })
        }
        if (key === 'ships' || key === 'kept') add(key, value)
        else if (key === 'lost') few && value ? row.open.push('lost') : add('lost', Math.abs(value))
        else if (key === 'out') add('out', mixed.has(i) ? -value : Math.abs(value))
        else add(value < 0 ? 'out' : 'back', Math.abs(value))
      })
      if (told && !row.open.includes('lost')) row.lost ??= 0
      return row
    })
    if (few) notes.push('Ships lost seems to count ships. Write what each lost ship had cost instead.')
    const apart = counted.filter(row => keyOf(beside, row.job)), signed = has('amount')
    const { jobs, notes: more } = gather(counted.filter(row => !apart.includes(row)))
    for (const row of apart) {
      const lent = keyOf(beside, row.job) === 'loan'
      for (const [key, value] of lent ? [['otherIn', row.back], ['otherOut', row.out]] : [['bought', (row.out ?? 0) - (row.back ?? 0)]]) if (value) wallet[key] = (wallet[key] ?? 0) + value
      notes.push(lent ? `\u201c${row.job}\u201d stands under the wallet, because borrowed money is not earned.` : `\u201c${row.job}\u201d stands under Ships bought, because a new ship is still yours.`)
    }
    const { ends, note } = signed ? follow(names, kept, role) : {}
    if (note) notes.push(note)
    for (const { key, text, at: line } of purse) {
      const value = money(text)
      if (value === null) problems.push({ line, name: accounts[key], key, text, why: `Line ${line}: ${accounts[key]} needs a number` })
      else wallet[key] = (wallet[key] ?? 0) + (key === 'before' || key === 'after' || key === 'bought' && !minus ? value : Math.abs(value))
    }
    if (ends && wallet.before === undefined && wallet.after === undefined) Object.assign(wallet, ends)
    const faulty = new Set(counted.filter(row => row.open.length).map(row => (row.job || nobody).toLowerCase()))
    const full = job => signed && !faulty.has(job.name.toLowerCase()) ? { ...job, out: job.out ?? 0, back: job.back ?? 0 } : job
    const strangers = range(width).filter(i => !role[i] && names[i] && !keyOf(heading, names[i]) && kindOf(rows, i).numbers).map(i => `\u201c${names[i]}\u201d`)
    if (strangers.length && !chosen) notes.push(`Left out, because nobody told what it is: ${G.list(strangers)}.`)
    const paid = signed || has('out') && has('back'), spare = range(width).some(i => !role[i] && kindOf(rows, i).numbers && !['day', 'none'].includes(keyOf(heading, names[i])))
    return {
      columns: names.map((name, i) => ({ name, sample: rows.map(parts => parts[i]).find(text => text) ?? '', role: role[i] })),
      jobs: jobs.map(full), wallet, lines: kept.length, left, notes: [...notes, ...more], problems,
      asks: !chosen && (!has('job') || !sure || !paid && spare),
    }
  }

  const pilots = [
    'Please answer with one line for every job you flew this week.',
    'Went out: fuel, repairs, tolls, ammunition and goods you paid for.',
    'Came back: what buyers paid you, also insurance.',
    'Ships lost: what a lost ship had cost, or 0.',
    'Goods left: what you paid for goods still unsold or unused, or 0.',
    'For example: Asa, Ore, 1200, 4650, 0, 300',
    'Pilot, Job, Went out, Came back, Ships lost, Goods left',
  ].join('\n')

  G.reader = { money, count, cell, cells, gather, read, roles, pilots }
}
