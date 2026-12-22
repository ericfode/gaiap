globalThis.G ??= {}
{
  const G = globalThis.G
  const { sum } = G

  const titles = { job: 'Job', ships: 'Ships', out: 'Went out', back: 'Came back', lost: 'Ships lost', kept: 'Goods kept' }
  const accounts = { before: 'Wallet before', after: 'Wallet after', bought: 'Ships bought', otherIn: 'Other money in', otherOut: 'Other money out' }
  const columns = {
    job: ['job', 'work', 'route'],
    ships: ['ships'],
    ship: ['ship', 'pilot'],
    out: ['went out', 'out', 'money out', 'spent', 'cost', 'costs'],
    back: ['came back', 'back', 'money back', 'sales', 'income'],
    amount: ['amount', 'credits'],
    lost: ['ships lost', 'lost', 'lost ships'],
    kept: ['goods kept', 'kept', 'stock change'],
  }
  const readings = {
    before: ['wallet before'],
    after: ['wallet after'],
    bought: ['ships bought'],
    otherIn: ['other money in', 'other in'],
    otherOut: ['other money out', 'other out'],
  }
  const amounts = ['out', 'back', 'lost', 'kept']
  const nobody = 'No job named'
  const keyOf = (names, text) => Object.keys(names).find(key => names[key].includes(text.toLowerCase().replace(/[^a-z ]/g, '').trim()))

  const money = text => {
    const bare = String(text).replace(/\s|cr$/gi, '').replace(/^\((.+)\)$/, '-$1').replace(/^[\u2212\u2013]/, '-')
    const short = bare.match(/^([+-]?)(\d+)(?:[.,](\d{1,6}))?([km])$/i)
    const long = bare.match(/^([+-]?)(\d+|\d{1,3}(?:[.,']\d{3})+)(?:[.,](\d{1,2}))?$/)
    const [, sign, whole, part = '', unit = ''] = short ?? long ?? []
    if (!whole) return null
    const value = Math.round(Number(`${whole.replace(/\D/g, '')}.${part || 0}`) * ({ k: 1e3, m: 1e6 }[unit.toLowerCase()] ?? 1) * 100)
    return sign === '-' ? -value : value
  }
  const count = text => /^\d[\d.,'\s]*$/.test(text) ? Number(text.replace(/\D/g, '')) : null
  const readers = { ships: count, out: money, back: money, lost: money, kept: money }

  const cell = (key, text) => {
    const bare = String(text ?? '').trim()
    if (!bare || key === 'job') return { value: bare || null }
    const value = readers[key](bare)
    if (value === null) return { value: null, wrong: `\u201c${bare}\u201d is not a number` }
    if (key === 'back' && value < 0) return { value: null, wrong: 'Money that left belongs under Went out' }
    return { value: key === 'kept' ? value : Math.abs(value) }
  }

  const gather = rows => {
    const jobs = new Map(), problems = []
    for (const row of rows) {
      const name = row.job || nobody, key = name.toLowerCase()
      const job = jobs.get(key) ?? { name, ships: null, crew: new Set(), out: null, back: null, lost: null, kept: null }
      jobs.set(key, job)
      for (const part of amounts) if (row[part] != null) job[part] = (job[part] ?? 0) + row[part]
      if (row.ship) job.crew.add(row.ship)
      if (row.ships == null) continue
      if (job.ships !== null && job.ships !== row.ships) problems.push(`${name} has ${job.ships} ships in one line and ${row.ships} in another`)
      job.ships = row.ships
    }
    return { jobs: [...jobs.values()].map(({ crew, ...job }) => ({ ...job, ships: job.ships ?? (crew.size || null) })), problems }
  }

  const split = (line, mark) => {
    const cells = ['']
    let quoted = false
    for (const letter of line) {
      if (letter === '"') quoted = !quoted
      else if (letter === mark && !quoted) cells.push('')
      else cells[cells.length - 1] += letter
    }
    return cells.map(text => text.trim())
  }
  const linesOf = text => text.replace(/^\ufeff/, '').split(/\r?\n/).map((line, i) => ({ line: line.replace(/^\s*\|(.*?)\|?\s*$/, '$1'), at: i + 1 })).filter(({ line }) => /[^\s|:-]/.test(line))
  const marks = ['\t', ';', '|', ',']
  const heads = (line, mark) => {
    const parts = split(line, mark), keys = parts.map(text => keyOf(columns, text))
    return !parts[0] && keys.filter(Boolean).length > 1 ? ['job', ...keys.slice(1)] : keys
  }
  const isHead = keys => keys.includes('job') && keys.filter(Boolean).length > 1

  const cells = text => linesOf(text).map(({ line }) => split(line, '\t'))

  const read = text => {
    const lines = linesOf(text), mark = marks.find(mark => lines.some(({ line }) => isHead(heads(line, mark))))
    if (!mark) return null
    const start = lines.findIndex(({ line }) => isHead(heads(line, mark))), head = heads(lines[start].line, mark)
    const problems = [], rows = [], wallet = {}
    for (const { line, at } of lines.slice(start + 1)) {
      const parts = split(line, mark), reading = keyOf(readings, parts[0])
      if (isHead(heads(line, mark)) || /^(total|sum|week|unexplained|all jobs)\b/i.test(parts[head.indexOf('job')] ?? '')) continue
      if (reading) {
        const value = money(parts.slice(1).filter(Boolean).join(mark))
        if (value === null) problems.push(`Line ${at}: ${accounts[reading]} needs a number`)
        else wallet[reading] = (wallet[reading] ?? 0) + Math.abs(value)
        continue
      }
      if (parts.length !== head.length) {
        problems.push(`Line ${at} has ${parts.length} cells, the first line has ${head.length}`)
        continue
      }
      const row = { job: parts[head.indexOf('job')], ship: parts[head.indexOf('ship')] }
      for (const key of ['ships', ...amounts]) {
        const { value, wrong } = cell(key, parts[head.indexOf(key)])
        if (wrong) problems.push(`Line ${at}, ${titles[key]}: ${wrong}`)
        row[key] = value
      }
      const paid = head.includes('amount') && parts[head.indexOf('amount')]
      if (paid) {
        const value = money(paid)
        if (value === null) problems.push(`Line ${at}: \u201c${paid}\u201d is not a number`)
        else row[value < 0 ? 'out' : 'back'] = (row[value < 0 ? 'out' : 'back'] ?? 0) + Math.abs(value)
      }
      rows.push(row)
    }
    const { jobs, problems: clashes } = gather(rows), ledger = head.includes('amount')
    const full = job => ledger ? { ...job, out: job.out ?? 0, back: job.back ?? 0, lost: job.lost ?? (head.includes('lost') ? 0 : null) } : job
    return { jobs: jobs.map(full), wallet, lines: rows.length, problems: [...problems, ...clashes] }
  }

  const reckon = ({ jobs, wallet = {} }) => {
    const priced = jobs.filter(job => job.out !== null && job.back !== null)
    const blank = jobs.filter(job => !priced.includes(job)).map(job => job.name)
    const told = priced.length > 0 && !blank.length
    const valued = priced.map(job => ({ ...job, value: job.back - job.out - (job.lost ?? 0) + (job.kept ?? 0) }))
    const total = key => sum(valued, job => job[key] ?? 0)
    const { before, after, bought = 0, otherIn = 0, otherOut = 0 } = wallet
    const own = before == null || after == null ? null : after - before - otherIn + otherOut + bought
    const earned = told ? total('value') : null
    const says = own === null ? null : own - total('lost') + total('kept')
    const gap = says === null || !told ? null : says - earned
    const crew = sum(jobs, job => job.ships ?? 0)

    const flown = valued.filter(job => job.ships), peak = Math.max(0, ...flown.map(job => Math.abs(job.value / job.ships)))
    const units = job => job.ships || (peak ? Math.max(1, Math.abs(job.value) / peak) : 1)
    const sorted = valued.map(job => ({ ...job, units: units(job), each: job.value / units(job) })).toSorted((a, b) => b.each - a.each || b.value - a.value)
    let start = 0
    const bars = Object.fromEntries(sorted.map((job, at) => {
      const bar = { ...job, at, start }
      start += job.units
      return [job.name, bar]
    }))
    const eachs = sorted.map(job => job.each), reach = Math.max(...eachs.map(Math.abs), 1)
    const spare = gap ? Math.max(start * 0.06, Math.abs(gap) / reach) : 0
    const flat = !sorted.length && own !== null && crew > 0
    const mean = flat ? own / crew : (says ?? total('value')) / (start || 1)
    const high = [...eachs, mean, gap ? gap / spare : 0]

    const byValue = sorted.toSorted((a, b) => a.value - b.value), last = byValue[0], open = Math.abs(gap ?? 0)
    const unsure = sorted.filter(job => job.lost === null).map(job => job.name)
    const first = !told || unsure.length ? null : open > 0 && open >= -last.value ? { look: 'gap', loss: Math.max(0, -last.value) } : { look: 'job', name: last.name, steady: gap === null || byValue.length < 2 ? null : last.value + open < byValue[1].value }
    return {
      bars, blank, unsure, told, first, flat, mean, ships: crew, earned, says, gap: gap ?? 0, known: gap !== null, spare, units: flat ? crew : start,
      up: Math.max(0, ...high), down: Math.max(0, ...high.map(value => -value)),
      sums: Object.fromEntries(['out', 'back', 'lost', 'kept'].map(key => [key, total(key)])),
    }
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

  const pilots = [
    'Please answer with one line for every job you flew this week.',
    'Went out: fuel, repairs, tolls, ammunition and goods you paid for. Came back: credits you were paid. Ships lost: what a lost ship had cost, or 0.',
    'For example: Asa, Ore, 1200, 4650, 0',
    'Pilot, Job, Went out, Came back, Ships lost',
  ].join('\n')

  G.ledger = { titles, accounts, amounts, money, cell, cells, gather, read, reckon, write, pilots }
}
