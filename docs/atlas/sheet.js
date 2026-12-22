globalThis.G ??= {}
{
  const G = globalThis.G
  const { sum, ledger, reader } = G
  const { amounts, accounts } = ledger

  const role = key => ['before', 'after', 'bought'].includes(key) ? 'kept' : key in accounts ? 'out' : key
  const parts = ['ships', ...amounts]
  const lower = text => String(text ?? '').trim().toLowerCase()
  const filled = row => ['job', ...parts].some(key => String(row[key] ?? '').trim())
  const crewOf = value => Number.isInteger(value) ? G.num(value) : String(Math.round(value * 10) / 10)
  const write = (key, value) => value == null ? '' : key === 'job' ? value : key === 'ships' ? crewOf(value) : G.amount(value)
  const valueOf = (row, key) => reader.cell(key, row[key]).value
  const texts = job => ({ ...Object.fromEntries(['job', ...parts].map(key => [key, write(key, key === 'job' ? job.name : job[key])])), ...job.crew && { crew: job.crew } })
  const paid = row => amounts.some(key => valueOf(row, key) !== null)
  const rowOf = (rows, name) => rows.findIndex(row => lower(row.job) === lower(name))

  const pilots = row => new Map((row.crew ?? []).flatMap(({ who }) => who).map(who => [lower(who), who]))
  const shares = rows => {
    const jobs = new Map()
    for (const who of rows.flatMap(row => [...pilots(row).keys()])) jobs.set(who, (jobs.get(who) ?? 0) + 1)
    return row => sum([...pilots(row).keys()], who => 1 / jobs.get(who))
  }

  const again = (row, job) => (row?.crew ?? []).filter(one => job.crew?.some(two => one.who.every(who => two.who.some(name => lower(name) === lower(who)))))
  const without = (row, gone) => {
    const crew = row.crew.filter(one => !gone.includes(one))
    const left = key => {
      const value = valueOf(row, key), rest = (value ?? 0) - sum(gone, one => one[key] ?? 0)
      return value === null || !rest && !crew.length ? null : key === 'kept' ? rest : Math.max(0, rest)
    }
    return { ...row, crew, ...Object.fromEntries(amounts.map(key => [key, write(key, left(key))])) }
  }

  const join = (rows, jobs, { instead = false } = {}) => {
    const start = rows.filter(filled), named = shares(start), told = new Map()
    const all = jobs.reduce((all, job) => {
      const at = rowOf(all, job.name), row = all[at], open = job.open ?? []
      if (!row || parts.some(key => reader.cell(key, row[key]).wrong)) return [...all, texts(job)]
      const old = instead ? again(row, job) : [], left = old.length ? without(row, old) : row
      const sums = amounts.filter(key => job[key] != null && (key !== 'lost' || valueOf(left, key) !== null || !paid(left)))
      if (open.includes('ships') || job.crew || job.ships != null) told.set(at, open.includes('ships') ? null : job.crew ? 0 : job.ships)
      return all.with(at, {
        ...left,
        ...Object.fromEntries(sums.map(key => [key, write(key, (valueOf(left, key) ?? 0) + job[key])])),
        ...Object.fromEntries(open.map(key => [key, ''])),
        ...(left.crew || job.crew) && { crew: reader.together([...left.crew ?? [], ...job.crew ?? []]) },
      })
    }, start)

    const share = shares(all)
    return all.map((row, i) => {
      const was = start[i], more = told.get(i)
      if (!was) return row.crew ? { ...row, ships: write('ships', share(row)) } : row
      if (more === undefined && share(row) === named(was)) return row
      const ships = paid(was) ? valueOf(was, 'ships') : 0
      if (ships === null || more === null) return { ...row, ships: '' }
      const others = ships - named(was)
      return { ...row, ships: write('ships', Math.max(0, (Math.abs(others) < 0.06 ? 0 : others) + (more ?? 0) + share(row))) }
    })
  }

  const plainly = line => line.trim().replace(/\s+/g, ' ').toLowerCase()
  const linesIn = text => text.split(/\r?\n/).map(plainly).filter(line => /\d/.test(line) && !/^for example/.test(line))
  const unheard = (text, heard, top = 0) => text.split(/\r?\n/).filter((line, i) => i < top || !heard.includes(plainly(line))).join('\n')

  const waiting = ({ from, to, ships, each, moved, stay, blank }) => moved || blank || !stay ? null : { from, to, ships: Math.min(ships, stay), each }
  const next = (sheet, { jobs, wallet, week }) => {
    const { promise = null, guards, last } = sheet, sent = name => promise?.to === name ? promise.ships : promise?.from === name ? -promise.ships : 0
    const shelf = Object.fromEntries(jobs.map(job => [job.name, (last?.shelf?.[job.name] ?? 0) + (job.kept ?? 0)]).filter(([, value]) => value > 0))
    return {
      rows: jobs.map(job => ({ job: job.name, ships: write('ships', job.ships === null ? null : job.ships + sent(job.name)) })).filter(row => row.ships !== '0' || shelf[row.job]),
      wide: Object.keys(shelf).length > 0,
      wallet: wallet.after == null ? {} : { before: G.amount(wallet.after) },
      last: { jobs, wallet, shelf, promise: promise ?? (week.last?.promise ? waiting(week.last.promise) : null), crew: [...new Map(sheet.rows.flatMap(row => [...pilots(row)])).values()] },
      ...guards && { guards },
    }
  }

  const answered = (rows, jobs) => jobs.flatMap(job => again(rows[rowOf(rows, job.name)], job).flatMap(({ who }) => who).map(who => ({ who, job: job.name })))
  const silent = ({ rows, last }) => {
    const heard = new Set(rows.flatMap(row => [...pilots(row).keys()]))
    return heard.size ? (last?.crew ?? []).filter(who => !heard.has(lower(who))) : []
  }
  const divided = (rows, jobs) => {
    const told = new Map(jobs.flatMap(job => [...pilots(job)])), busy = who => rows.filter(row => pilots(row).has(who)).length
    return [...told].map(([key, who]) => ({ who, jobs: busy(key) })).filter(({ jobs }) => jobs > 1)
  }

  const some = (list, one) => list.length > 3 ? G.count(list.length, one) : G.list(list)
  const few = list => list.length > 3 ? `${list.slice(0, 2).join(', ')} and ${list.length - 2} more` : G.list(list)
  const count = found => `${G.capital(G.count(found.lines, 'line'))} read, ${G.count(found.jobs.length, 'job')} found.`
  const tale = (found, how, before, after, skipped = 0) => {
    const cash = Object.keys(found.wallet), named = list => G.list(list.map(key => accounts[key]))
    if (how !== 'replace' && !found.jobs.length) return `${named(cash)} filled in.`
    if (how === 'new') return count(found)
    if (how === 'replace') return `Replaced your table. ${count(found)}`
    const rowFor = job => before.rows[rowOf(before.rows, job.name)], names = list => list.map(job => job.name)
    const twice = answered(before.rows, found.jobs), who = [...new Set(twice.map(one => one.who))], where = [...new Set(twice.map(one => one.job))], one = who.length === 1
    const old = names(found.jobs.filter(job => rowFor(job) && paid(rowFor(job)))), fresh = names(found.jobs.filter(job => !rowFor(job)))
    const stay = cash.filter(key => String(before.wallet[key] ?? '').trim() && reader.cell(role(key), before.wallet[key]).value !== found.wallet[key]), split = divided(after.rows, found.jobs), missing = silent(after)
    return [
      `Added ${G.count(found.lines, 'line')}${skipped ? `, ${G.num(skipped)} ${skipped > 1 ? 'were' : 'was'} there before` : ''}.`,
      who.length && how === 'correct' ? one ? `${who[0]}\u2019s new answer replaced the old one.` : `The new answers of ${some(who, 'pilot')} replaced the old ones.`
        : who.length ? `${some(who, 'pilot')} had answered for ${where.length > 1 ? 'the same jobs' : where[0]} before. Both answers count now, the ${one ? 'ship' : 'ships'} once.`
        : old.length && `${some(old, 'job')} ${old.length > 1 ? 'were' : 'was'} there already, so the numbers were added up.`,
      fresh.length && `${some(fresh, 'job')} ${fresh.length > 1 ? 'are' : 'is'} new.`,
      split.length === 1 ? `${split[0].who} flew ${G.word(split[0].jobs)} jobs and counts as part of a ship on each.` : split.length && `${G.capital(G.word(split.length))} pilots flew several jobs and count as part of a ship on each.`,
      stay.length && `${named(stay)} ${stay.length > 1 ? 'stay' : 'stays'} as you wrote it.`,
      missing.length && `No answer yet from ${few(missing)}.`,
    ].filter(Boolean).join(' ')
  }

  G.sheet = { role, lower, filled, crewOf, write, texts, join, linesIn, unheard, next, answered, count, tale }
}
