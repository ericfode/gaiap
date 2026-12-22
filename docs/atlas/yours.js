globalThis.G ??= {}
{
  const G = globalThis.G
  const { h, ledger } = G
  const { titles, accounts, amounts } = ledger

  const example = {
    rows: [
      { job: 'Plates', ships: '6', out: '22,900', back: '41,300', lost: '0' },
      { job: 'Ore', ships: '12', out: '18,400', back: '31,250', lost: '0' },
      { job: 'Ice', ships: '5', out: '9,800', back: '6,150', lost: '0' },
      { job: 'Far run', ships: '8', out: '14,700', back: '19,900', lost: '12,450' },
    ],
    wallet: { before: '60,000', after: '79,480', bought: '12,450', otherIn: '', otherOut: '' },
    example: true,
  }
  const nothing = { rows: [], wallet: { before: '', after: '', bought: '', otherIn: '', otherOut: '' } }
  const hints = {
    ships: 'Ships that flew this job',
    out: 'Fuel, repairs, tolls, ammunition and goods you paid for',
    back: 'Credits that arrived. Leave out what buyers still owe you',
    lost: 'What a lost ship had cost. Write 0 if none was lost',
    kept: 'Cost of unsold goods now, less what lay there at the start',
    before: 'Treasury, every pilot\u2019s purse and credits locked in buy orders, at the start',
    after: 'The same count at the end',
    bought: 'Ships bought this week, also to replace lost ones',
    otherIn: 'Loans and money that owners put in',
    otherOut: 'Stations, loans paid back, money that owners took out',
  }
  let sheet = structuredClone(example), past = null, wide = false

  const reader = key => key === 'before' || key === 'after' ? 'kept' : key in accounts ? 'out' : key
  const tidy = (key, text) => {
    const { value } = ledger.cell(reader(key), text)
    return value === null || key === 'job' ? text.trim() : key === 'ships' ? G.num(value) : G.amount(value)
  }
  const face = (key, text = '') => {
    const { value } = ledger.cell(reader(key), text)
    return value === null || key === 'job' ? text : G.num(key === 'ships' ? value : value / 100)
  }

  const filled = row => Object.values(row).some(text => String(text ?? '').trim())
  const keys = () => ['job', 'ships', 'out', 'back', 'lost', ...wide ? ['kept'] : []]
  const shown = () => [...sheet.rows, {}]

  const digest = () => {
    const rows = [], wrong = new Set()
    sheet.rows.forEach((texts, i) => {
      if (!filled(texts)) return
      const row = {}
      for (const key of keys()) {
        const { value, wrong: why } = ledger.cell(key, texts[key])
        row[key] = value
        if (why) wrong.add(`${i}:${key}`) && (row.why ??= `${texts.job || 'No job named'}, ${titles[key]}: ${why}.`)
      }
      rows.push(row)
    })
    const wallet = {}
    let why = rows.find(row => row.why)?.why
    for (const [key, text] of Object.entries(sheet.wallet)) {
      const { value, wrong: fault } = ledger.cell(reader(key), text)
      if (value !== null) wallet[key] = value
      if (fault) wrong.add(`w:${key}`) && (why ??= `${accounts[key]}: ${fault}.`)
    }
    const { jobs, problems } = ledger.gather(rows)
    const week = ledger.reckon({ jobs, wallet })
    return { rows, wallet, jobs, wrong, week: { ...week, wrong: why ?? problems[0] ?? null, example: !!sheet.example } }
  }

  const whole = value => value == null ? '' : G.num(value / 100, { sign: true })
  const input = (id, key, text, name, bad, tip) => h`<input data-cell="${id}:${key}" value="${face(key, text)}" aria-label="${name}"${key !== 'job' && h` inputmode="decimal"`}${bad && h` aria-invalid="true"`} autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="next"${tip && h` title="${tip}"`}>`

  const line = (row, i, found) => {
    const name = String(row.job ?? '').trim() || (i < sheet.rows.length ? `line ${i + 1}` : 'new job')
    const parts = i < sheet.rows.length && filled(row) ? found.own.get(i) : null
    return h`<tr${i === sheet.rows.length && h` data-new`}${found.look && name === found.look && h` data-here`}>${keys().map(key => h`<td data-name="${titles[key]}" data-key="${key}">${input(i, key, row[key], key === 'job' ? `Job, ${name}` : `${name}, ${titles[key]}`, found.wrong.has(`${i}:${key}`))}</td>`)}<td class="result"${parts?.value < 0 && h` data-low`}>${parts ? parts.text : ''}</td><td class="away">${i < sheet.rows.length && h`<button type="button" data-drop="${i}" aria-label="Remove ${name}">\u00d7</button>`}</td></tr>`
  }
  const own = found => new Map(sheet.rows.map((texts, i) => {
    if (!filled(texts)) return [i, null]
    const { out, back, lost, kept } = Object.fromEntries(amounts.map(key => [key, ledger.cell(key, texts[key]).value]))
    if (out === null || back === null) return [i, { text: '?' }]
    const value = back - out - (lost ?? 0) + (kept ?? 0)
    return [i, { value, text: `${lost === null ? '\u2264 ' : ''}${whole(value)}` }]
  }))

  const purse = (found) => {
    const { week } = found, ready = week.known
    return h`<div class="purse"><h3>The wallet</h3><div class="purses">${Object.entries(accounts).map(([key, title]) => h`<label><span>${title.replace('Wallet b', 'B').replace('Wallet a', 'A')}</span>${input('w', key, sheet.wallet[key], title, found.wrong.has(`w:${key}`), hints[key])}</label>`)}</div></div>
    <dl class="proof"><div><dt>All jobs together</dt><dd>${week.told ? whole(week.earned) : '?'}</dd></div><div><dt>The wallet says</dt><dd>${ready ? whole(week.says) : '?'}</dd></div><div data-gap><dt>${ready && !week.gap ? 'They agree' : 'Nobody can explain'}</dt><dd>${ready ? week.gap ? whole(week.gap) : '0' : '?'}</dd></div></dl>`
  }

  const body = found => h`<table><thead><tr>${keys().map(key => h`<th scope="col" data-key="${key}"${hints[key] && h` data-tip="${hints[key]}"`}>${titles[key]}</th>`)}<th scope="col">Result</th><td></td></tr></thead><tbody>${shown().map((row, i) => line(row, i, found))}</tbody></table>${purse(found)}`

  const tools = () => h`${sheet.rows.length || sheet.example ? h`<button type="button" data-do="clear">Start empty</button>` : h`<button type="button" data-do="example">Show the example</button>`}<button type="button" data-do="ask">Copy a message for your pilots</button><button type="button" data-do="copy">Copy this table</button><button type="button" data-do="shelf" aria-pressed="${String(wide)}">Count unsold goods</button>${past && h`<button type="button" data-do="undo">Undo</button>`}`

  G.yours = {
    html: () => {
      G.figures.own.state.week = digest().week
      return h`<section class="yours" id="yours"><h2>Open your own books</h2><p>Type over this example, or paste a table from your own sheet into any cell. Nothing leaves this page.</p><div class="books"><form class="sheet" autocomplete="off"><div class="lines"></div><div class="tools"></div><p class="note" role="status"></p></form><div data-figure="own"></div></div></section>`
    },

    open(section, figure) {
      const form = section.querySelector('form'), part = name => section.querySelector(`.${name}`)
      const cellAt = id => form.querySelector(`[data-cell="${CSS.escape(id)}"]`)
      const note = text => { part('note').textContent = text }
      const stored = box => {
        const [row, key] = box.dataset.cell.split(':')
        return (row === 'w' ? sheet.wallet : sheet.rows[row] ?? {})[key] ?? ''
      }

      const paint = () => {
        const found = digest()
        found.own = own(found)
        found.look = figure.now.look
        G.paint(part('lines'), body(found))
        G.paint(part('tools'), tools())
        for (const box of form.querySelectorAll('[data-cell]')) {
          const text = face(box.dataset.cell.split(':')[1], stored(box))
          if (box !== document.activeElement && box.value !== text) box.value = text
        }
      }
      const show = (ms = 420) => {
        figure.show({ set: { week: digest().week, look: '', split: 1 }, ms })
        paint()
      }
      const swap = (next, text) => {
        past = sheet
        sheet = next
        if (document.activeElement?.dataset?.cell) document.activeElement.blur()
        wide = next.rows.some(row => String(row.kept ?? '').trim())
        note(text)
        show(900)
      }
      const write = (box, text) => {
        const [row, key] = box.dataset.cell.split(':')
        delete sheet.example
        if (row === 'w') sheet.wallet[key] = text
        else (sheet.rows[row] ??= {})[key] = text
      }
      const take = ({ jobs, wallet, lines }) => swap({
        rows: jobs.map(job => Object.fromEntries(Object.entries({ job: job.name, ships: job.ships, ...Object.fromEntries(amounts.map(key => [key, job[key]])) }).map(([key, value]) => [key, value == null ? '' : key === 'job' ? value : tidy(key, String(key === 'ships' ? value : value / 100))]))),
        wallet: { ...nothing.wallet, ...Object.fromEntries(Object.entries(wallet).map(([key, value]) => [key, G.amount(value)])) },
      }, `${G.capital(G.count(lines, 'line'))} read, ${G.count(jobs.length, 'job')} found.`)
      const read = text => {
        const found = ledger.read(text)
        if (!found) return false
        if (found.problems.length) note(`${found.problems[0]}.${found.problems.length > 1 ? ` ${G.count(found.problems.length - 1, 'more line')} like that.` : ''} Nothing was changed.`)
        else if (!found.jobs.length) note('The table has no lines yet. Nothing was changed.')
        else take(found)
        return true
      }
      const spread = (box, grid) => {
        const [row, key] = box.dataset.cell.split(':'), columns = keys(), from = columns.indexOf(key), next = structuredClone(sheet)
        delete next.example
        grid.forEach((cells, i) => cells.forEach((text, j) => {
          const column = columns[from + j]
          if (column) (next.rows[Number(row) + i] ??= {})[column] = tidy(column, text)
        }))
        swap(next, `${G.capital(G.count(grid.length, 'line'))} pasted.`)
      }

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

      const acts = {
        clear: () => {
          swap(structuredClone(nothing), 'Empty. Start with a job and its ships.')
          cellAt('0:job').focus()
        },
        example: () => swap(structuredClone(example), ''),
        undo: () => {
          const back = past
          swap(back, 'Back to the table before.')
          past = null
          paint()
        },
        shelf: () => {
          wide = !wide
          show()
        },
        ask: () => copy(ledger.pilots, 'Copied. Send it to your pilots, then paste the message with their answers into any cell.'),
        copy: () => {
          const { rows, wallet } = digest()
          copy(ledger.write({ jobs: rows, wallet }), 'Copied. Paste it into your sheet, or back in here next week.')
        },
      }

      form.addEventListener('submit', event => event.preventDefault())
      form.addEventListener('input', event => {
        if (!event.target.dataset.cell) return
        write(event.target, event.target.value)
        show()
      })
      form.addEventListener('change', event => {
        const { cell } = event.target.dataset
        if (!cell) return
        write(event.target, tidy(cell.split(':')[1], event.target.value))
        sheet.rows = sheet.rows.filter((row, i) => filled(row ?? {}) || String(i) === event.relatedTarget?.dataset?.cell?.split(':')[0])
        paint()
      })
      form.addEventListener('paste', event => {
        const text = event.clipboardData?.getData('text/plain') ?? '', box = event.target
        if (!/[\t\n;|]/.test(text.trim())) return
        event.preventDefault()
        if (read(text)) return
        if (box.dataset.cell && !box.dataset.cell.startsWith('w') && text.includes('\t')) return spread(box, ledger.cells(text))
        note('No line names a job. Start the table with a line such as Job, Ships, Went out, Came back, Ships lost.')
      })
      form.addEventListener('keydown', event => {
        const [row, key] = event.target.dataset.cell?.split(':') ?? [], by = { Enter: 1, ArrowDown: 1, ArrowUp: -1 }[event.key]
        if (!by || row === 'w' || row == null) return
        event.preventDefault()
        cellAt(`${Number(row) + by}:${key}`)?.focus()
      })
      form.addEventListener('focusin', ({ target }) => {
        if (!target.dataset.cell) return
        target.value = stored(target)
        target.select()
      })
      form.addEventListener('focusout', ({ target }) => target.dataset.cell && (target.value = face(target.dataset.cell.split(':')[1], stored(target))))
      form.addEventListener('click', event => {
        const act = event.target.closest('[data-do]')?.dataset.do, drop = event.target.closest('[data-drop]')?.dataset.drop
        if (act) acts[act]()
        if (drop == null) return
        const next = structuredClone(sheet), [gone] = next.rows.splice(drop, 1)
        delete next.example
        swap(next, `${gone.job || 'The line'} removed.`)
        cellAt(`${Math.min(drop, sheet.rows.length)}:job`)?.focus()
      })
      section.querySelector('.fig').addEventListener('click', event => event.target.closest('[data-tap]') && paint())
      section.addEventListener('dragover', event => event.dataTransfer?.types.includes('Files') && event.preventDefault())
      section.addEventListener('drop', async event => {
        const file = event.dataTransfer?.files[0]
        if (!file) return
        event.preventDefault()
        if (!read(await file.text())) note(`No line in ${file.name} names a job. Start it with a line such as Job, Ships, Went out, Came back, Ships lost.`)
      })

      paint()
    },
  }
}
