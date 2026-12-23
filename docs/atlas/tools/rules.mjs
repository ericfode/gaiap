import { readFileSync, writeFileSync } from 'node:fs'

const [source = new URL('../../../STANDARD.md', import.meta.url), target = new URL('../rules.js', import.meta.url)] = process.argv.slice(2)
const text = readFileSync(source, 'utf8')

const escape = part => part.replace(/&/g, '&amp;').replace(/</g, '&lt;')
const inline = part => escape(part)
  .replace(/`([^`]+)`/g, '<code>$1</code>')
  .replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>')
  .replace(/\*([^*]+)\*/g, '<i>$1</i>')
  .replace(/\[([^\]]+)\]\(([^)]+)\)/g, (_, label, url) => `<a href="${/^https?:/.test(url) ? url : `https://github.com/ericfode/gaiap/blob/main/${url}`}" target="_blank" rel="noopener">${label}</a>`)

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
  if (lines[0].startsWith('```')) return `<pre>${escape(lines.slice(1, -1).join('\n'))}</pre>`
  return `<p>${inline(lines.join(' '))}</p>`
}

const slug = title => title.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '')
const parts = []
let part, rule
const open = (id, title, into) => {
  rule = { id, title, part: into, html: '' }
  part.rules.push(rule)
}

for (const chunk of text.split(/\n{2,}/).map(piece => piece.trim()).filter(Boolean)) {
  const [heading, ...after] = chunk.split('\n')
  const chapter = heading.match(/^## (?:(\d+) · )?(.+)/)
  const section = heading.match(/^### (.+)/)
  const numbered = chunk.match(/^\*\*([\d.]+) · ([^*]+?)\.?\*\* ?([\s\S]*)/)
  if (chapter) {
    part = { id: chapter[1] ?? slug(chapter[2]), title: chapter[2], rules: [] }
    parts.push(part)
    rule = null
  } else if (part && section) open(slug(section[1]), section[1], part.id)
  else if (part && numbered) {
    open(numbered[1], numbered[2], part.id)
    rule.html += block(numbered[3])
    continue
  } else if (!part) continue
  const body = chapter || section ? after.join('\n').trim() : chunk
  if (!body) continue
  if (!rule) open(part.id, part.title, part.id)
  rule.html += block(body)
}

const rules = Object.fromEntries(parts.flatMap(({ rules }) => rules).map(({ id, ...rest }) => [id, rest]))
const book = parts.map(({ id, title, rules }) => ({ id, title, rules: rules.map(({ id }) => id) }))
writeFileSync(target, `globalThis.G ??= {}\nG.rules = ${JSON.stringify(rules, null, 1)}\nG.book = ${JSON.stringify(book, null, 1)}\n`)
console.log(`${Object.keys(rules).length} rules in ${book.length} parts`)
