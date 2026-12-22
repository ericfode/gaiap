globalThis.G ??= {}
{
  const G = globalThis.G
  const { h, ledger, reader } = G
  const { titles, accounts, amounts } = ledger

  const example = {
    rows: [
      { job: 'Plates', ships: '6', out: '22,900', back: '41,300', lost: '0' },
      { job: 'Ore', ships: '12', out: '18,400', back: '31,250', lost: '0' },
      { job: 'Ice', ships: '5', out: '9,800', back: '6,150', lost: '0' },
      { job: 'Far run', ships: '8', out: '14,700', back: '19,900', lost: '12,450' },
    ],
    wallet: { before: '60,000', after: '79,480', bought: '12,450' },
    example: true,
  }
  const hints = {
    ships: 'Ships that flew this job',
    out: 'Fuel, repairs, tolls, ammunition and goods you paid for. Not ships',
    back: 'What buyers paid, also insurance for a lost ship. Not loans or deposits',
    lost: 'What a lost ship had cost, or 0. Not how many were lost',
    kept: 'What you paid for goods still in store, or handed to another job, less what lay there at the start',
    before: 'Treasury, faction money that pilots hold, credits in buy orders, and what others owe you, at the start',
    after: 'The same count at the end',
    bought: 'Ships bought, less money from ships you sold',
    otherIn: 'Loans, deposits and money that owners put in',
    otherOut: 'Stations, loans paid back, money that owners took out. Tax and rent are a line of their own',
  }
  const nameless = 'No job named', store = 'gaiap-own-books', most = 60
  const strict = ['ships', 'out', 'back', 'lost'], signedOnes = ['before', 'after', 'bought']

  let sheet = structuredClone(example), past = [], future = [], pastes = {}, draft = null, live = null, other = null

  const filled = row => Object.values(row).some(text => String(text ?? '').trim())
  const same = (a, b) => ['job', 'ships', ...amounts].every(key => (a[key] ?? '') === (b[key] ?? ''))
  const borrowed = () => !!sheet.example && sheet.rows.some(row => example.rows.some(one => same(one, row)))
  const open = () => !!sheet.wide || sheet.rows.some(row => String(row.kept ?? '').trim())
  const keys = () => ['job', 'ships', 'out', 'back', 'lost', ...open() ? ['kept'] : []]

  const save = () => {
    try {
      if (!past.length && !future.length && JSON.stringify(sheet) === JSON.stringify(example)) return localStorage.removeItem(store)
      const used = new Set([sheet, ...[...past, ...future].map(step => step.sheet)].map(one => one.source?.paste))
      pastes = Object.fromEntries(Object.entries(pastes).filter(([id]) => used.has(id)))
      localStorage.setItem(store, JSON.stringify({ sheet, past, future, pastes }))
    } catch {
      return
    }
  }
  const sound = one => Array.isArray(one?.rows) && one.rows.every(row => row && typeof row === 'object') && !!one.wallet && typeof one.wallet === 'object'
  const load = () => {
    try {
      const kept = JSON.parse(localStorage.getItem(store))
      if (!sound(kept?.sheet)) return
      sheet = kept.sheet
      pastes = kept.pastes ?? {}
      ;[past, future] = [kept.past, kept.future].map(steps => (steps ?? []).filter(step => sound(step?.sheet)))
    } catch {
      return
    }
  }

  const crewOf = value => Number.isInteger(value) ? G.num(value) : String(Math.round(value * 10) / 10)
  const role = key => signedOnes.includes(key) ? 'kept' : key in accounts ? 'out' : key
  const write = (key, value) => value == null ? '' : key === 'job' ? value : key === 'ships' ? crewOf(value) : G.amount(value)
  const tidy = (key, text) => {
    const { value } = reader.cell(role(key), text)
    return value === null || key === 'job' ? text.trim() : write(key, value)
  }
  const face = (key, text = '') => {
    const { value } = reader.cell(role(key), text)
    return value === null || key === 'job' ? text : key === 'ships' ? crewOf(value) : G.num(value / 100)
  }

  const before = () => sheet.last && { ...sheet.last, week: ledger.reckon({ jobs: sheet.last.jobs, wallet: sheet.last.wallet, guards: sheet.guards }) }
  const rowOf = name => sheet.rows.findIndex(row => (String(row.job ?? '').trim() || nameless) === name)
  const slips = () => (sheet.source?.open ? sheet.source.slips ?? [] : []).filter(({ job, key, was }) => rowOf(job) >= 0 && reader.cell(key, sheet.rows[rowOf(job)][key]).value === was)
  const digest = () => {
    const faults = [], rows = []
    sheet.rows.forEach((texts, i) => {
      if (!filled(texts)) return
      const job = String(texts.job ?? '').trim() || nameless
      rows.push(Object.fromEntries(keys().map(key => {
        const { value, wrong } = reader.cell(key, texts[key])
        if (wrong) faults.push({ id: `${i}:${key}`, job, key, text: `${job}, ${titles[key]}: ${wrong}.` })
        return [key, value]
      })))
    })
    const wallet = {}
    for (const key of Object.keys(accounts)) {
      const { value, wrong } = reader.cell(role(key), sheet.wallet[key])
      if (value !== null) wallet[key] = value
      if (wrong) faults.push({ id: `w:${key}`, job: 'w', key, text: `${accounts[key]}: ${wrong}.` })
    }
    const { jobs } = reader.gather(rows), [fault] = faults, [slip] = slips()
    const week = { ...ledger.reckon({ jobs, wallet, last: before() ?? null, guards: sheet.guards }), wrong: fault?.text ?? (slip ? `${slip.brief}.` : null), wrongAt: fault ?? slip ?? null, mend: !fault && slip?.value != null ? ['mend:0', `Write ${G.amount(slip.value)}`] : null, example: borrowed(), promise: sheet.promise ?? null }
    return { rows, jobs, wallet, week, wrong: new Set(faults.map(one => one.id)) }
  }

  const whole = value => value == null ? '' : G.num(value / 100, { sign: true })
  const button = (act, words, look, off) => h`<button type="button" data-k="do-${act}" data-do="${act}"${look && h` data-look="${look}"`}${off && h` aria-disabled="true"`}>${words}</button>`
  const input = (id, key, text, name, bad, tip) => h`<input data-cell="${id}:${key}" value="${face(key, text)}" aria-label="${name}"${strict.includes(key) && h` inputmode="decimal"`}${bad && h` aria-invalid="true"`}${key === 'job' && !text && h` placeholder="Job name"`} autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="next"${tip && h` data-tip="${tip}"`}>`

  const shelfOf = name => sheet.last?.shelf?.[name] ?? 0
  const resultOf = texts => {
    const { out, back, lost, kept } = Object.fromEntries(amounts.map(key => [key, reader.cell(key, texts[key]).value]))
    if (out === null || back === null) return { text: '?' }
    if (ledger.counted({ out, back, lost })) return { value: back - out + (kept ?? 0), text: `\u2264 ${whole(back - out + (kept ?? 0))}` }
    const value = back - out - (lost ?? 0) + (kept ?? 0)
    return { value, text: `${lost === null || kept === null && shelfOf(String(texts.job ?? '').trim()) > 0 ? '\u2264 ' : ''}${whole(value)}` }
  }
  const line = (row, i, found, look) => {
    const fresh = i === sheet.rows.length, job = String(row.job ?? '').trim(), name = job || (fresh ? 'new job' : `line ${i + 1}`)
    const result = !fresh && filled(row) ? resultOf(row) : null
    return h`<tr${fresh && h` data-new`}${look && job === look && h` data-here`}>${keys().map(key => h`<td data-name="${titles[key]}" data-key="${key}">${input(i, key, row[key], key === 'job' ? `Job, ${name}` : `${name}, ${titles[key]}`, found.wrong.has(`${i}:${key}`))}</td>`)}<td class="result"${result?.value < 0 && h` data-low`}>${result?.text}</td><td class="away">${!fresh && h`<button type="button" data-drop="${i}" aria-label="Remove ${name}">\u00d7</button>`}</td></tr>`
  }
  const table = (found, look) => {
    const longest = key => Math.max(3, ...sheet.rows.map(row => face(key, String(row[key] ?? '')).length)), wide = Math.max(...amounts.map(longest))
    return h`<table${wide > 7 && h` data-long`} style="${[`--job: ${Math.min(14, longest('job'))}`, ...['ships', ...amounts].map(key => `--${key}: ${longest(key)}`)].join('; ')}"><thead><tr>${keys().map(key => h`<th scope="col" data-key="${key}"${hints[key] && h` data-tip="${hints[key]}"`}>${titles[key]}</th>`)}<th scope="col">Result</th><td></td></tr></thead><tbody>${[...sheet.rows, {}].map((row, i) => line(row, i, found, look))}</tbody></table>`
  }

  const proof = week => {
    const chain = week.chain ?? [{ id: 'jobs', name: 'All jobs together', value: week.earned }, ...week.known ? [{ id: 'gap', name: 'Nobody can explain', value: week.gap }] : []]
    const agreed = chain.some(one => one.id === 'gap' && !one.value)
    return h`${chain.length > 0 && h`<dl class="proof">${chain.map(({ id, name, value }) => h`<div data-k="proof-${id}" data-line="${id}"><dt>${id === 'gap' && agreed ? 'Cash agrees' : name}</dt><dd>${value ? whole(value) : '0'}</dd></div>`)}</dl>`}${agreed ? h`<p class="aside">The wallet cannot check lost ships and goods. That count is your own.</p>` : !week.known && week.told && h`<p class="aside">Write the wallet before and after, and it checks your list.</p>`}`
  }
  const short = title => title.replace('Wallet b', 'B').replace('Wallet a', 'A')
  const purse = found => h`<div class="purse"><h3>The wallet</h3><div class="purses"${Object.values(sheet.wallet).some(text => String(text).length > 9) && h` data-long`}>${Object.entries(accounts).map(([key, title]) => h`<label><span>${short(title)}</span>${input('w', key, sheet.wallet[key], title, found.wrong.has(`w:${key}`), hints[key])}</label>`)}</div></div>${proof(found.week)}`

  const needed = columns => {
    const known = columns.map(one => one.role), any = role => known.includes(role) || known.includes('amount')
    return !known.includes('job') ? 'Which column names the job?' : known.includes('check') && (known.includes('back') || known.includes('out')) ? '' : !any('back') ? 'Which column is the money that came back?' : !any('out') ? 'Which column is the money that went out?' : ''
  }
  const few = (list, say) => h`${list.slice(0, 2).map(say)}${list.length > 2 && `And ${G.count(list.length - 2, 'more line')} like that.`}`
  const ended = text => /[.?!]$/.test(text) ? text : `${text}.`
  const strip = () => {
    const { source } = sheet
    if (!source?.open) return ''
    const { left, notes, problems, doubts = [], weeks } = source, asks = [needed(source.columns), ...doubts.map(ended)].filter(Boolean)
    return h`<div class="roles" role="group" aria-labelledby="roles"><h3 id="roles">This is how your table was read</h3>${asks.map(ask => h`<p class="ask">${ask}</p>`)}${slips().map((one, i) => h`<p class="ask">${ended(one.text)}</p>${one.value != null && button(`mend:${i}`, `Write ${G.amount(one.value)}`)}`)}${weeks && h`<label class="weeks"><b>Which week?</b><select data-week>${weeks.list.map(({ id, name }) => h`<option value="${id}"${id === weeks.now && h` selected`}>${G.capital(name)}</option>`)}</select></label>`}<div class="columns">${source.columns.map(({ name, sample, role: chosen }, i) => h`<label data-k="role-${i}"${!chosen && h` data-left`}><b>${name || `Column ${i + 1}`}</b><small>${sample || 'empty'}</small><select data-role="${i}">${reader.roles.map(([id, title]) => h`<option value="${id}"${id === (chosen ?? '') && h` selected`}>${title}</option>`)}</select></label>`)}</div>${problems.length > 0 && h`<p>${few(problems, ({ why }) => `${ended(why)} `)}</p>`}${left.length > 0 && h`<p>Left out: ${few(left, ({ text, why }) => `\u201c${text}\u201d ${ended(why)} `)}</p>`}${notes.length > 0 && h`<p>${notes.slice(0, 4).map(text => `${ended(text)} `)}${notes.length > 4 && `And ${G.num(notes.length - 4)} more.`}</p>`}${button('fine', 'Looks right', 'strong')}</div>`
  }

  const quick = week => h`${week.unsure?.length > 0 && !borrowed() && button('safe', 'No ship was lost')}${!open() && button('shelf', 'Count unsold goods')}${(past.length > 0 || future.length > 0) && button('undo', 'Undo', '', !past.length)}${future.length > 0 && button('redo', 'Redo')}`
  const more = week => borrowed() ? button('ask', 'Copy a message for your pilots')
    : h`${week.told && !week.wrong && !week.unsure?.length && button('week', 'Start next week', week.known ? 'strong' : '')}${button('ask', 'Copy a message for your pilots')}${sheet.rows.length > 0 && button('copy', 'Copy this table')}${sheet.rows.length > 0 ? button('clear', 'Start empty') : button('example', 'Show the example')}`
  const intro = () => `${borrowed() ? 'Type over this example, or paste a table from your own sheet into any cell.' : 'One line for each job. Or paste a table from your own sheet into any cell.'} It stays in this browser.`
  const help = h`<details class="help"><summary>What goes where?</summary><dl>${Object.entries(hints).map(([key, text]) => h`<div><dt>${titles[key] ?? accounts[key]}</dt><dd>${ended(text)}</dd></div>`)}</dl></details>`

  const linesIn = text => text.split(/\r?\n/).map(line => line.trim().replace(/\s+/g, ' ').toLowerCase()).filter(line => /\d/.test(line) && !/^for example/.test(line))
  const textsOf = job => Object.fromEntries(['job', 'ships', ...amounts].map(key => [key, key === 'job' ? job.name : write(key, job[key])]))
  const lower = text => String(text ?? '').trim().toLowerCase()
  const join = (rows, jobs) => jobs.reduce((all, job) => {
    const at = all.findIndex(row => lower(row.job) === lower(job.name)), row = all[at], parts = ['ships', ...amounts]
    if (!row || parts.some(key => reader.cell(key, row[key]).wrong)) return [...all, textsOf(job)]
    const sums = parts.filter(key => job[key] != null).map(key => [key, reader.cell(key, row[key]).value]).filter(([key, value]) => value !== null || key !== 'lost' || !row.out && !row.back)
    return all.with(at, { ...row, ...Object.fromEntries(sums.map(([key, value]) => [key, write(key, (value ?? 0) + job[key])])), ...Object.fromEntries((job.open ?? []).map(key => [key, ''])) })
  }, rows.filter(filled))
  const verdict = found => {
    const { state, word, figure, note } = G.figures.own.sign({ ...G.figures.own.state, step: 0, look: '', week: found.week })
    return h`<button type="button" class="verdict" data-do="see" data-state="${state}"><b>${word}</b>${figure && h`<b>${figure}</b>`}<span>${note}</span></button>`
  }

  const step = (next, what) => {
    other = null
    past = [...past, { sheet, what }].slice(-most)
    future = []
    sheet = next
  }
  const headed = text => {
    const [first = []] = reader.cells(text)
    return first.length > 1 && first.every(cell => !/\d/.test(cell))
  }
  const columnOf = (text, key) => {
    const list = text.replace(/^\s*\n|\s+$/g, '').split(/\r?\n/).map(line => line.trim()), said = list.filter(Boolean)
    if (said.length < 2 || /[\t;|]/.test(text)) return null
    if (key === 'job') return said.every(line => line.length <= 32 && !/[,:]|^\W*\d|\d{4}|\d.*\D.*\d/.test(line)) ? list : null
    const fits = line => !line || !reader.cell(key, line).wrong, cut = !fits(list[0]) && !/\d/.test(list[0]) ? list.slice(1) : list
    return cut.filter(fits).length * 2 > cut.length && cut.every(line => fits(line) || /^\d/.test(line)) ? cut : null
  }

  const answers = text => !!reader.worded(text) || /,.*,/.test(text) && !!reader.read(text)?.jobs.some(job => job.out !== null || job.back !== null)

  const acts = {
    clear(at) {
      at.swap({ rows: [], wallet: {} }, 'the empty table', 'Empty. Start with a job and its ships.')
      at.cell('0:job').focus()
    },
    example: at => at.swap(structuredClone(example), 'the example', ''),
    undo: at => at.turn(past, future, 'Taken back'),
    redo: at => at.turn(future, past, 'Done again'),
    fine(at) {
      sheet = { ...sheet, source: { ...sheet.source, open: false } }
      at.refresh()
      at.cell('0:job').focus({ preventScroll: true })
    },
    shelf(at, name) {
      sheet = { ...sheet, wide: true }
      at.refresh()
      at.cell(`${Math.max(0, at.rowOf(name))}:kept`)?.focus()
    },
    sold(at, name) {
      const row = at.rowOf(name)
      if (row >= 0) at.swap({ ...sheet, rows: sheet.rows.map((one, i) => i === row ? { ...one, kept: G.amount(-shelfOf(name)) } : one) }, `the goods of ${name}`, `${name} used up goods for ${G.num(shelfOf(name) / 100)} cr.`)
    },
    see: at => at.section.querySelector('.fig').scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }),
    instead: () => other?.(),
    guard(at, name) {
      const guard = !digest().week.bars[name]?.guard
      at.swap({ ...sheet, guards: { ...sheet.guards, [name]: guard } }, `what ${name} is for`, guard ? `${name} protects. It stays grey, and no ship is moved to or from it.` : `${name} counts like every other job.`)
    },
    forget: at => at.swap({ ...sheet, last: { ...sheet.last, promise: null } }, 'the dropped plan', 'The plan is dropped.'),
    mend(at, n) {
      const one = slips()[n]
      if (one) at.swap({ ...sheet, rows: sheet.rows.map((row, i) => i === rowOf(one.job) ? { ...row, [one.key]: G.amount(one.value) } : row) }, `${one.job}, ${titles[one.key]}`, `${one.job}, ${titles[one.key]}: ${G.amount(one.value)} instead of ${G.amount(one.was)}.`)
    },
    safe: at => at.swap({ ...sheet, rows: sheet.rows.map(row => filled(row) && !String(row.lost ?? '').trim() ? { ...row, lost: '0' } : row) }, 'the zeros under Lost ships', 'Every empty cell under Lost ships says 0 now.'),
    loan(at, name) {
      const row = at.rowOf(name)
      if (row < 0) return
      const { back, out } = Object.fromEntries(['back', 'out'].map(key => [key, reader.cell(key, sheet.rows[row][key]).value ?? 0]))
      const wallet = Object.fromEntries([['otherIn', back], ['otherOut', out]].filter(([, value]) => value).map(([key, value]) => [key, G.amount((reader.cell('out', sheet.wallet[key]).value ?? 0) + value)]))
      at.swap({ ...sheet, rows: sheet.rows.filter((_, i) => i !== row), wallet: { ...sheet.wallet, ...wallet } }, `the move of ${name}`, `${name} is no job now. It stands under ${G.list(Object.keys(wallet).map(key => accounts[key]))}.`)
    },
    fix(at, place) {
      const cut = place.lastIndexOf(':'), name = place.slice(0, cut), key = place.slice(cut + 1)
      if (key === 'kept' && !open()) return acts.shelf(at, name)
      at.cell(name === 'w' ? `w:${key}` : `${Math.max(0, at.rowOf(name))}:${key}`)?.focus()
    },
    promise(at) {
      const move = G.figures.own.moves(at.figure.now)
      if (!move) return
      const { from, to, ships, each } = move
      at.swap({ ...sheet, promise: { from, to, ships, each } }, 'the planned move', `Written down: ${G.count(ships, 'ship')} from ${from} to ${to}. Next week shows whether it paid.`, {})
    },
    week(at) {
      const { jobs, wallet } = digest(), { promise = null } = sheet
      const crew = job => job.ships === null ? null : job.ships + (promise?.to === job.name ? promise.ships : promise?.from === job.name ? -promise.ships : 0)
      const shelf = Object.fromEntries(jobs.map(job => [job.name, shelfOf(job.name) + (job.kept ?? 0)]).filter(([, value]) => value > 0))
      at.swap({
        rows: jobs.map(job => ({ job: job.name, ships: write('ships', crew(job)) })).filter(row => row.ships !== '0' || shelf[row.job]),
        wide: Object.keys(shelf).length > 0,
        wallet: wallet.after == null ? {} : { before: G.amount(wallet.after) },
        last: { jobs, wallet, promise, shelf },
        ...sheet.guards && { guards: sheet.guards },
      }, 'the new week', `A new week, with the same jobs${promise ? ' and the move you wrote down' : ''}. Fill in what went out, what came back and the wallet at the end.`)
      at.cell('0:out')?.focus()
    },
    ask: at => at.copy(reader.pilots, 'Copied. Send it to your pilots, then paste the message with their answers into any cell.'),
    copy(at) {
      const { rows, wallet } = digest()
      at.copy(ledger.write({ jobs: rows, wallet }), 'Copied. Paste it into your sheet, or back in here on another device.')
    },
  }

  load()

  G.yours = {
    html: () => {
      G.figures.own.state.week = digest().week
      return h`<section class="yours" id="yours"><h2>Open your own books</h2><p class="intro">${intro()}</p><div class="books"><form class="sheet" autocomplete="off"><div class="begin"></div><div class="gist"></div><div class="read"></div><div class="lines"></div><div class="tools quick"></div>${help}<div class="money"></div><div class="tools more"></div><p class="note" role="status"></p></form><div data-figure="own"></div></div></section>`
    },

    open(section, figure) {
      const form = section.querySelector('form'), part = name => section.querySelector(`.${name}`)
      const cell = id => form.querySelector(`[data-cell="${CSS.escape(id)}"]`)
      const note = (text, act) => G.paint(part('note'), text ? h`<span>${text}</span>${act && h` ${button(...act)}`}` : '')
      const stored = box => {
        const [row, key] = box.dataset.cell.split(':')
        return (row === 'w' ? sheet.wallet : sheet.rows[row] ?? {})[key] ?? ''
      }

      const paint = (found = digest()) => {
        G.paint(part('intro'), intro())
        G.paint(part('begin'), borrowed() ? button('clear', 'Write my own', 'strong') : '')
        G.paint(part('gist'), verdict(found))
        G.paint(part('read'), strip())
        G.paint(part('lines'), table(found, figure.now.look))
        G.paint(part('quick'), quick(found.week))
        G.paint(part('money'), purse(found))
        G.paint(part('more'), more(found.week))
        for (const box of form.querySelectorAll('[data-cell]')) {
          const text = face(box.dataset.cell.split(':')[1], stored(box))
          if (box !== document.activeElement && box.value !== text) box.value = text
        }
        for (const box of form.querySelectorAll('[data-role]')) box.value = sheet.source.columns[box.dataset.role].role ?? ''
        for (const box of form.querySelectorAll('[data-week]')) box.value = sheet.source.weeks.now
      }
      const refresh = (ms = 420, rest = {}) => {
        const found = digest()
        figure.show({ set: { week: found.week, look: '', split: 1, ...rest }, ms })
        paint(found)
        save()
      }
      const settled = work => {
        const held = document.activeElement, id = form.contains(held) && held.dataset.cell, act = held?.dataset?.do
        if (id) held.blur()
        work()
        if (id && !matchMedia('(pointer: coarse)').matches) (cell(id) ?? cell('0:job')).focus({ preventScroll: true })
        if (act && !document.activeElement?.dataset?.do) form.querySelector(`[data-do="${act === 'undo' ? 'redo' : 'undo'}"]`)?.focus({ preventScroll: true })
      }
      const swap = (next, what, text, rest = { step: 0, sent: 1, move: null }) => settled(() => {
        step(next, what)
        refresh(900, rest)
        note(text)
      })
      const turn = (from, to, said) => from.length && settled(() => {
        const back = from.pop()
        to.push({ sheet, what: back.what })
        sheet = back.sheet
        refresh(600, { step: 0, sent: 1, move: null })
        note(`${said}: ${back.what}.`)
      })

      const type = (box, text) => {
        const [row, key] = box.dataset.cell.split(':')
        draft ??= sheet
        sheet = row === 'w' ? { ...sheet, wallet: { ...sheet.wallet, [key]: text } } : { ...sheet, rows: Object.assign([...sheet.rows], { [row]: { ...sheet.rows[row], [key]: text } }) }
        if (sheet.source?.open) sheet.source = { ...sheet.source, touched: true }
      }
      const titleOf = box => {
        const [row, key] = box.dataset.cell.split(':')
        return row === 'w' ? accounts[key] : key === 'job' ? 'the name of a job' : `${sheet.rows[row]?.job?.trim() || `line ${Number(row) + 1}`}, ${titles[key]}`
      }

      const fill = (found, base, source) => ({
        ...base,
        rows: source.base ? join(source.base, found.jobs) : found.jobs.map(textsOf),
        wallet: { ...base.wallet, ...Object.fromEntries(Object.entries(found.wallet).filter(([key]) => !source.base || !found.jobs.length || !String(base.wallet?.[key] ?? '').trim()).map(([key, value]) => [key, G.amount(value)])) },
        ...found.weeks && !source.base && { last: found.last ? { jobs: found.last, wallet: {}, promise: null, shelf: {} } : null },
        source,
      })
      const sourceOf = (found, paste, columns = found.columns ?? []) => {
        const { left = [], notes = [], problems = [], doubts = [], slips = [], weeks = null } = found, plain = columns.every(one => (reader.roles.find(([id]) => id === one.role)?.[1] ?? '').toLowerCase() === String(one.name).toLowerCase())
        return { paste, columns, left, notes, problems, doubts, slips, weeks, open: !!needed(columns) || found.headed && !plain || left.length + notes.length + problems.length + doubts.length + slips.length > 0 || !!weeks }
      }
      const count = found => `${G.capital(G.count(found.lines, 'line'))} read, ${G.count(found.jobs.length, 'job')} found.`
      const chosenWay = (found, text) => {
        const rows = sheet.rows.filter(filled), names = new Set(rows.map(row => lower(row.job))), shared = found.jobs.filter(job => names.has(lower(job.name))).length
        const heard = sheet.heard ?? [], lines = linesIn(text), again = heard.length > 0 && lines.length > 0
        if (borrowed() || !rows.length) return 'new'
        if (again && lines.every(line => heard.includes(line))) return 'known'
        if (again && heard.every(line => lines.includes(line))) return 'replace'
        return found.headed && !found.columns.some(one => one.role === 'pilot') && shared * 2 > Math.min(names.size, found.jobs.length) ? 'replace' : 'add'
      }
      const tale = (found, how, rows, wallet) => {
        const cash = Object.keys(found.wallet), stay = cash.filter(key => String(wallet[key] ?? '').trim() && reader.cell(role(key), wallet[key]).value !== found.wallet[key]), named = list => G.list(list.map(key => accounts[key]))
        if (how !== 'replace' && !found.jobs.length) return `${named(cash)} filled in.`
        if (how === 'new') return count(found)
        if (how === 'replace') return `Replaced your table. ${count(found)}`
        const names = rows.map(row => lower(row.job)), [old, fresh] = [true, false].map(there => found.jobs.filter(job => names.includes(lower(job.name)) === there).map(job => job.name)), some = list => list.length > 3 ? G.count(list.length, 'job') : G.list(list)
        return `Added ${G.count(found.lines, 'line')}.${old.length ? ` ${some(old)} ${old.length > 1 ? 'were' : 'was'} there already, so the numbers were added up.` : ''}${fresh.length ? ` ${some(fresh)} ${fresh.length > 1 ? 'are' : 'is'} new.` : ''}${stay.length ? ` ${named(stay)} ${stay.length > 1 ? 'stay' : 'stays'} as you wrote it.` : ''}`
      }
      const take = (text, what, way) => {
        const rows = borrowed() ? [] : sheet.rows.filter(filled), values = rows.map(row => Object.fromEntries(['ships', ...amounts].map(key => [key, reader.cell(key, row[key]).value]))), plain = reader.read(text)
        if (plain?.left.length && !plain.jobs.length && !Object.keys(plain.wallet).length) {
          note(`Left out: ${plain.left.slice(0, 2).map(({ text, why }) => `\u201c${text}\u201d ${why}`).join(', ')}.`)
          return true
        }
        if (!plain || !plain.jobs.length && !Object.keys(plain.wallet).length && !plain.problems.length) return false
        const how = way ?? chosenWay(plain, text), found = how === 'add' ? reader.read(text, null, { above: values }) : plain, was = sheet
        if (how === 'known') {
          const table = plain.headed && !plain.columns.some(one => one.role === 'pilot')
          note('You pasted this before, so nothing was added.', ['instead', table ? 'Replace everything with it' : 'Add it again'])
          other = () => take(text, what, table ? 'replace' : 'add')
          return true
        }
        const paste = String(Date.now()), { rows: _, example: __, source, heard = [], ...kept } = borrowed() ? { wallet: {} } : sheet
        pastes[paste] = text
        const base = how === 'add' ? { ...kept, heard: [...heard, ...linesIn(text)] } : { ...kept, heard: linesIn(text) }
        swap(fill(found, base, { ...sourceOf(found, paste), ...how === 'add' && { base: rows } }), what, '')
        note(tale(found, how, rows, kept.wallet), how === 'new' ? null : !found.jobs.length ? ['undo', 'Undo'] : ['instead', how === 'add' ? 'Replace everything instead' : 'Add it instead'])
        other = how === 'new' ? null : () => {
          sheet = was
          past = past.slice(0, -1)
          take(text, what, how === 'add' ? 'replace' : 'add')
        }
        return true
      }
      const reread = box => {
        const { source } = sheet, turned = box.dataset.week != null, at = Number(box.dataset.role), columns = turned ? source.columns : source.columns.map((one, i) => i === at ? { ...one, role: box.value } : one)
        const week = turned ? Number(box.value) : source.weeks?.now ?? null, what = turned ? 'the other week' : `how \u201c${columns[at].name || `Column ${at + 1}`}\u201d was read`
        const found = reader.read(pastes[source.paste], columns.map(one => one.role ?? ''), { week })
        step(found ? fill(found, sheet, { ...sourceOf(found, source.paste, columns), ...source.base && { base: source.base }, open: true }) : { ...sheet, source: { ...source, columns } }, what)
        refresh(600)
        note(found ? `${count(found)}${source.touched ? ' What you typed since is gone, Undo brings it back.' : ''}` : '')
      }
      const spread = (box, all, text = '') => {
        const [row, key] = box.dataset.cell.split(':'), columns = keys(), from = columns.indexOf(key), left = text && key === 'job' ? reader.read(text, columns)?.left ?? [] : []
        const grid = all.filter(cells => !left.some(one => cells.includes(one.text) || cells.join('\t').trim() === one.text)), start = borrowed() ? { rows: [], wallet: {} } : sheet, rows = [...start.rows]
        const covered = grid.filter((cells, i) => cells.some((text, j) => columns[from + j] && String(rows[Number(row) + i]?.[columns[from + j]] ?? '').trim())).length
        grid.forEach((cells, i) => cells.forEach((text, j) => {
          const column = columns[from + j], at = Number(row) + i
          if (column) rows[at] = { ...rows[at], [column]: tidy(column, text) }
        }))
        swap({ ...start, rows: [...rows].map(one => one ?? {}).filter(filled) }, 'the pasted cells', `${G.capital(G.count(grid.length, 'line'))} pasted${covered ? `, over what stood in ${covered === grid.length ? covered === 1 ? 'it' : 'them' : G.num(covered)}` : ''}.`)
        const told = `${part('note').textContent}${left.length ? ` Left out: ${G.list(left.map(one => `\u201c${one.text}\u201d`))}.` : ''}`
        if (covered || left.length) note(told, covered ? ['undo', 'Undo'] : null)
      }
      const lost = ['No table in this text. Ask your pilots for lines that can be read.', ['ask', 'Copy a message for your pilots']]

      const copy = async (text, done) => {
        try {
          await navigator.clipboard.writeText(text)
          note(done)
        } catch {
          const box = document.createElement('textarea')
          box.value = text
          box.readOnly = true
          box.setAttribute('aria-label', 'Text to copy')
          part('note').replaceChildren('Copy this: ', box)
          box.focus()
          box.select()
          if (document.execCommand('copy')) note(done)
        }
      }

      live = { section, figure, cell, swap, turn, refresh, copy, rowOf }

      form.addEventListener('submit', event => event.preventDefault())
      form.addEventListener('input', event => {
        if (!event.target.dataset.cell) return
        type(event.target, event.target.value)
        note('')
        refresh()
      })
      form.addEventListener('change', event => {
        const box = event.target
        if (box.dataset.role != null || box.dataset.week != null) return reread(box)
        if (!box.dataset.cell) return
        if (box.dataset.cell.endsWith(':job') && answers(box.value)) {
          sheet = draft ?? sheet
          draft = null
          return take(box.value, 'the typed answer')
        }
        const what = titleOf(box), from = draft ?? sheet
        type(box, tidy(box.dataset.cell.split(':')[1], box.value))
        draft = null
        const next = { ...sheet, rows: sheet.rows.filter(filled) }
        sheet = from
        if (JSON.stringify(next) !== JSON.stringify(from)) step(next, what)
        paint()
        save()
      })
      form.addEventListener('paste', event => {
        const text = event.clipboardData?.getData('text/plain') ?? '', box = event.target, own = !borrowed() && sheet.rows.some(filled)
        if (!box.dataset.cell || !/[\t\n;|]/.test(text.trim()) && !answers(text)) return
        event.preventDefault()
        const [row, key] = box.dataset.cell.split(':'), inside = row !== 'w', column = inside && columnOf(text, key), loose = inside && text.includes('\t') && !Object.keys(reader.read(text)?.wallet ?? {}).length
        if (column) return spread(box, column.map(line => [line]))
        if (own && loose && !headed(text) && (key !== 'job' || filled(sheet.rows[row] ?? {}))) return spread(box, reader.cells(text), text)
        if (take(text, 'the pasted table')) return
        if (own && loose) return spread(box, reader.cells(text), text)
        note(...lost)
      })
      form.addEventListener('keydown', event => {
        const { cell: id } = event.target.dataset, letter = event.key.toLowerCase()
        if ((event.ctrlKey || event.metaKey) && !event.altKey && !draft && id && (letter === 'z' || letter === 'y')) {
          event.preventDefault()
          return letter === 'y' || event.shiftKey ? acts.redo(live) : acts.undo(live)
        }
        const [row, key] = id?.split(':') ?? [], by = { Enter: 1, ArrowDown: 1, ArrowUp: -1 }[event.key]
        if (event.key === 'Enter' && id && matchMedia('(max-width: 40em)').matches) {
          const order = row === 'w' ? Object.keys(accounts) : keys(), next = order[order.indexOf(key) + 1]
          event.preventDefault()
          return cell(next ? `${row}:${next}` : row === 'w' ? id : `${Number(row) + 1}:job`)?.focus()
        }
        if (!by || row === 'w' || row == null) return
        event.preventDefault()
        cell(`${Number(row) + by}:${key}`)?.focus()
      })
      form.addEventListener('focusin', ({ target }) => {
        if (!target.dataset.cell) return
        target.value = stored(target)
        target.select()
      })
      form.addEventListener('focusout', ({ target }) => target.dataset.cell && (target.value = face(target.dataset.cell.split(':')[1], stored(target))))
      form.addEventListener('click', event => {
        const drop = event.target.closest('[data-drop]')?.dataset.drop
        if (drop == null) return
        const gone = sheet.rows[drop].job?.trim() || 'the line'
        swap({ ...sheet, rows: sheet.rows.filter((_, i) => i !== Number(drop)) }, `the removal of ${gone}`, `${G.capital(gone)} removed.`)
        cell(`${Math.min(drop, sheet.rows.length)}:job`)?.focus()
      })
      section.querySelector('.fig').addEventListener('click', event => event.target.closest('[data-tap]') && paint())
      section.addEventListener('dragover', event => event.dataTransfer?.types.includes('Files') && event.preventDefault())
      section.addEventListener('drop', async event => {
        const file = event.dataTransfer?.files[0]
        if (!file) return
        event.preventDefault()
        if (!take(await file.text(), `the table from ${file.name}`)) note(...lost)
      })

      paint()
    },
  }

  globalThis.document?.addEventListener('click', event => {
    const pressed = event.target.closest?.('[data-do]')
    if (!pressed || !live?.section.isConnected || pressed.getAttribute('aria-disabled') === 'true') return
    if (!live.section.contains(pressed) && !pressed.closest('.answer')) return
    const [act, ...place] = pressed.dataset.do.split(':')
    acts[act]?.(live, place.join(':'))
  })
}
