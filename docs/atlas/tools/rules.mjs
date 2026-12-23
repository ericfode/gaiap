import { readFileSync, readdirSync, writeFileSync } from 'node:fs'

const [source = new URL('../../../STANDARD.md', import.meta.url), target = new URL('../rules.js', import.meta.url)] = process.argv.slice(2)
const text = readFileSync(source, 'utf8')
const home = 'https://github.com/ericfode/gaiap/blob/main/'

const escape = part => part.replace(/&/g, '&amp;').replace(/</g, '&lt;')
const inline = part => escape(part)
  .replace(/`([^`]+)`/g, '<code>$1</code>')
  .replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>')
  .replace(/\*([^*]+)\*/g, '<i>$1</i>')
  .replace(/\[([^\]]+)\]\(([^)]+)\)/g, (_, label, url) => `<a href="${/^https?:/.test(url) ? url : `${home}${url.startsWith('#') ? 'STANDARD.md' : ''}${url}`}" target="_blank" rel="noopener">${label}</a>`)

const cells = row => row.trim().replace(/^\||\|$/g, '').split('|').map(cell => inline(cell.trim()))
const table = lines => {
  const [head, , ...rows] = lines.map(cells)
  return `<div class="grid"><table><thead><tr>${head.map(cell => `<th scope="col">${cell}</th>`).join('')}</tr></thead><tbody>${
    rows.map(([first, ...rest]) => `<tr><th scope="row">${first}</th>${rest.map(cell => `<td>${cell}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
}
const list = (lines, tag, mark) => `<${tag}>${lines.join('\n').split(mark).filter(Boolean).map(item => `<li>${inline(item.trim())}</li>`).join('')}</${tag}>`

const block = chunk => {
  const lines = chunk.split('\n')
  if (lines[0].startsWith('|')) return table(lines)
  if (/^- /.test(lines[0])) return list(lines, 'ul', /^- /m)
  if (/^\d+\. /.test(lines[0])) return list(lines, 'ol', /^\d+\. /m)
  if (lines[0].startsWith('> ')) return `<blockquote>${inline(lines.map(line => line.replace(/^> ?/, '')).join(' '))}</blockquote>`
  if (lines[0] === '```mermaid') return ''
  if (lines[0].startsWith('```')) return `<pre>${escape(lines.slice(1, -1).join('\n'))}</pre>`
  return `<p>${inline(lines.join(' '))}</p>`
}

const plain = words => words.replace(/[`*]/g, '').replace(/\[([^\]]+)\]\([^)]+\)/g, '$1').replace(/[.,:]$/, '').trim()
const anchor = title => title.toLowerCase().replace(/[^\p{L}\p{N}\s-]/gu, '').trim().replace(/\s/g, '-')
const capital = words => words.charAt(0).toUpperCase() + words.slice(1)
const split = words => words.match(/^\*\*(.+?)\*\*\s*([\s\S]*)$/)?.slice(1) ?? [words, '']

const rules = {}
let at, rule
const open = (id, title, html = '') => rule = rules[id] = { title: plain(title), at, html }

const row = (line, head) => {
  const [mark, second, third] = line.trim().replace(/^\||\|$/g, '').split('|').map(cell => cell.trim())
  const id = plain(mark)
  if (!second.startsWith('**')) return open(id, second, `<p>${inline(third)}</p>`)
  const [title, rest] = split(second)
  const last = plain(head.trim().replace(/^\||\|$/g, '').split('|').at(-1) ?? '')
  const example = !/^The .* (above|below)$/.test(third) && third
  open(id, title, [rest && `<p>${inline(capital(rest))}</p>`, example && `<p>${last ? `<b>${last}:</b> ` : ''}${inline(example)}</p>`].filter(Boolean).join(''))
  return / below$/.test(third) && rule
}

for (const chunk of text.split(/\n{2,}/).map(piece => piece.trim()).filter(Boolean)) {
  const lines = chunk.split('\n'), heading = lines[0].match(/^#{2,3} (.+)/), numbered = chunk.match(/^\*\*([\d.]+) · /)
  if (heading) {
    at = anchor(heading[1])
    open(at, heading[1])
  } else if (!rule) continue
  else if (numbered) {
    const [title, rest] = split(chunk.replace(numbered[0], '**'))
    open(numbered[1], title, rest && block(rest))
  } else if (/^\| \*\*[\d.]+\*\* \|/.test(lines[2] ?? '')) rule = lines.slice(2).map(line => row(line, lines[0])).find(Boolean) ?? { html: '' }
  else rule.html += block(chunk)
}

const figures = new URL('../figures/', import.meta.url)
const used = [...new Set(readdirSync(figures).flatMap(name => [...readFileSync(new URL(name, figures), 'utf8').matchAll(/\brule: \[([^\]]*)\]/g)].flatMap(([, ids]) => [...ids.matchAll(/'([^']+)'/g)].map(([, id]) => id))))].sort()
const missing = used.filter(id => !rules[id])
if (missing.length) throw new Error(`The standard has no ${missing.join(', ')}`)
writeFileSync(target, `globalThis.G ??= {}\nG.rules = ${JSON.stringify(Object.fromEntries(used.map(id => [id, rules[id]])), null, 1)}\n`)
console.log(`${used.length} of ${Object.keys(rules).length} rules are shown`)
