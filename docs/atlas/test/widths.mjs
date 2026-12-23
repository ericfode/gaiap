import { readFileSync } from 'node:fs'

const home = new URL('../../', import.meta.url), browserOnly = /\/(page|player|tips|answer)\.js$/
for (const [, name] of readFileSync(new URL('index.html', home), 'utf8').matchAll(/src="(atlas\/[^"]+\.js)"/g)) if (!browserOnly.test(name)) await import(new URL(name, home))

const { G } = globalThis
const near = 4, widths = G.range(47).map(i => 320 + i * 20)
const plain = text => text.replace(/<[^>]+>/g, ' ').replace(/&#(\d+);/g, (_, n) => String.fromCharCode(n)).trim()
const read = (tag, name, other) => tag.match(new RegExp(`\\s${name}="([^"]*)"`))?.[1] ?? other
const number = (tag, name, other = 0) => Number(read(tag, name, other))

const textsOf = markup => {
  const found = [], stack = [{ x: 0, y: 0, fade: 1 }]
  for (const [part] of markup.matchAll(/<g\b[^>]*>|<\/g>|<text\b[^>]*>[\s\S]*?<\/text>/g)) {
    const { x, y, fade } = stack.at(-1)
    if (part === '</g>') stack.pop()
    else if (part.startsWith('<g')) {
      const [, dx = 0, dy = 0] = read(part, 'transform', '').match(/translate\(([-\d.]+)[ ,]*([-\d.]*)\)/) ?? []
      stack.push({ x: x + Number(dx), y: y + Number(dy || 0), fade: fade * number(part, 'opacity', 1) })
    } else {
      const tag = part.slice(0, part.indexOf('>') + 1), size = number(tag, 'font-size', 15), weight = number(tag, 'font-weight', 500)
      if (fade * number(tag, 'opacity', 1) < 0.35) continue
      const rows = [...part.matchAll(/<tspan x="([-\d.]+)" y="([-\d.]+)">([\s\S]*?)<\/tspan>/g)].map(([, left, base, text]) => [Number(left), Number(base), plain(text)])
      for (const [left, base, text] of rows.length ? rows : [[number(tag, 'x'), number(tag, 'y'), plain(part)]]) {
        const wide = tag.includes('Overpass Mono') ? text.length * size * 0.616 : G.width(text, size, weight)
        const from = x + left - wide * { start: 0, middle: 0.5, end: 1 }[read(tag, 'text-anchor', 'start')]
        if (text) found.push({ text, from, to: from + wide, top: y + base - size * 0.72, bottom: y + base })
      }
    }
  }
  return found
}

const choices = { choice: c => c.options.map(([value]) => value), switch: () => [0, 1], range: c => [c.min, (c.min + c.max) / 2, c.max], count: c => [c.min, c.max] }
const statesOf = (spec, view) => {
  const controls = now => [typeof spec.controls === 'function' ? spec.controls(now, { ...view, now }) : spec.controls].flat().filter(Boolean)
  const start = structuredClone(spec.state), steps = controls(start).find(c => c.kind === 'steps')
  const scenes = [start, { ...start, ...spec.rest }, ...(steps?.names ?? []).map((_, i) => ({ ...start, [steps.key]: i }))]
  return [
    ...scenes,
    ...(spec.tries ?? []).map(({ set }) => ({ ...start, ...set })),
    ...scenes.flatMap(now => controls(now).flatMap(c => (choices[c.kind]?.(c) ?? []).map(value => ({ ...now, [c.key]: value })))),
  ]
}

const faults = (texts, w) => [
  ...texts.filter(one => one.from < -3 || one.to > w + 1).map(one => `"${one.text}" leaves the side`),
  ...texts.flatMap((a, i) => texts.slice(i + 1).filter(b =>
    Math.min(a.to, b.to) - Math.max(a.from, b.from) > -near && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1.5).map(b => `"${a.text}" touches "${b.text}"`)),
]

let failures = 0
const asked = process.argv.slice(2)
for (const id of asked.length ? asked : Object.keys(G.figures)) {
  const spec = G.figures[id], issues = new Map()
  for (const w of widths) {
    const view = { w, narrow: w < 560, wide: w >= 900, id }
    for (const now of statesOf(spec, view)) for (const text of faults(textsOf(String(G.h`${spec.draw(now, { ...view, now }).body}`)), w))
      issues.set(text, { from: issues.get(text)?.from ?? w, to: w, now: issues.get(text)?.now ?? JSON.stringify(now) })
  }
  if (issues.size) failures++
  for (const [text, { from, to, now }] of issues) console.log(`✗ ${id}: ${text}, ${from} to ${to}px, ${now.slice(0, 120)}`)
}
console.log(failures ? `${failures} pictures with labels that touch` : `Labels keep apart in ${asked.length || Object.keys(G.figures).length} pictures at ${widths.length} widths`)
process.exitCode = failures ? 1 : 0
