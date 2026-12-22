import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

for (const name of ['kit', 'letters', 'shapes', 'icons', 'host', 'lantern', 'figures/push']) await import(`../${name}.js`)

const { G } = globalThis
const { lantern: L, figures: { push } } = G
const beside = name => fileURLToPath(new URL(name, import.meta.url))

const tones = Object.fromEntries([...readFileSync(beside('../base.css'), 'utf8').matchAll(/--([a-z-]+): light-dark\((#\w+), (#\w+)\)/g)].map(([, name, light, dark]) => [name, { light, dark }]))
tones.ground.dark = '#0d1117'

const partsOf = (step, view) => {
  const parts = {}, { group } = G
  G.group = (body, look) => parts[look?.k] = group(body, look)
  push.draw({ step }, { ...view, now: { step } })
  G.group = group
  return parts
}

const settle = 1.2, move = 1.3, each = 0.06, told = settle + move + 0.35, planned = told + 0.9
const motion = ({ tall, zero }) => `@media (prefers-reduced-motion: no-preference) {
.ships { transform-origin: ${tall ? `${G.snap(zero, 0.1)}px 0` : `0 ${G.snap(zero, 0.1)}px`}; animation: ships ${move}s cubic-bezier(.5,0,.15,1) both }
.told { animation: told .5s both }
.asked { animation: asked ${settle}s both }
.next { animation: next .9s cubic-bezier(.5,0,.15,1) both }
}
@keyframes ships { from { transform: ${tall ? 'translateY(var(--from)) scaleX(var(--long))' : 'translateX(var(--from)) scaleY(var(--long))'}; fill: var(--trade); fill-opacity: 1 } }
@keyframes told { from { opacity: 0 } }
@keyframes asked { from, 75% { opacity: 1 } }
@keyframes next { from { clip-path: inset(0 100% 0 0) } to { clip-path: inset(0 0 0 0) } }`

const later = (name, delay, body) => G.h`<g class="${name}" style="animation-delay:${delay.toFixed(2)}s">${body}</g>`

const blocks = view => {
  const now = push.ships(1, view), before = push.ships(0, view).bars
  return Object.entries(Object.groupBy(now.bars.map((bar, i) => ({ ...bar, before: before[i] })), bar => bar.job))
    .toSorted(([, [a]], [, [b]]) => a.at - b.at)
    .map(([, [first, ...rest]], i) => G.h`<path class="ships" style="--from:${first.before.at - first.at}px;--long:${(first.before.long / first.long).toFixed(3)};animation-delay:${(settle + i * each).toFixed(2)}s" d="${[first, ...rest].map(bar => bar.d).join('')}" fill="${G.ink(first.tone)}"${first.fade < 1 && G.h` fill-opacity="${first.fade}"`}/>`)
}

const money = value => G.num(value / 100, { sign: true })
const total = `${money(L.pushed)}\u00a0cr`
const asked = (x, y, size, at) => G.h`<g class="asked" opacity="0">${G.text(x, y, 'Good week?', { size, weight: 800, at })}</g>`

const wide = view => {
  const { zero, h } = push.ships(1, view), now = partsOf(1, view), next = partsOf(3, view), down = 14, high = h + 18, size = 36
  return { high, body: [
    later('told', told, next.measure),
    blocks(view),
    G.rule(0, zero, view.w, zero, { tone: 'ink', size: 2 }),
    now.total,
    asked(view.w / 2, zero - 44, 26, 'middle'),
    later('told', told, [now.gap, L.jobs.map(job => now[`name-${job.id}`]), G.text(0, zero + 25, 'Every bar is one ship: what it earned or what it lost', { size: 15, tone: 'soft' })]),
    later('next', planned, G.group(next.adds, { y: down, x: 0 })),
    later('told', planned + 0.9, [
      G.text(0, high - 24, total, { size, weight: 800, tone: 'build' }),
      G.text(G.width(total, size, 800) + 14, high - 24, 'projected for next week, same ships', { size: 18, weight: 600 }),
    ]),
  ] }
}

const tall = view => {
  const { w } = view, { zero, h } = push.ships(1, view), now = partsOf(1, view), top = h + 34, row = 27, thick = 26
  const names = G.list(L.close.map(id => L.jobs.find(job => job.id === id).name)), moved = G.sum(L.room, room => room.ships * room.each)
  const steps = [['This week', L.result, 'trade', 1], [`${names} closed`, L.pushed - L.result - moved, 'build', 0.42], [`${G.sum(L.room, room => room.ships)} ships moved`, moved, 'trade', 0.42]]
  const long = (w - 6) / L.pushed, end = top + thick + 32 + steps.length * row
  return { high: end + 32, body: [
    blocks(view),
    G.rule(zero, 106, zero, h, { tone: 'ink', size: 2 }),
    now.total,
    asked(zero + 30, h / 2 + 60, 24, 'start'),
    later('told', told, L.jobs.map(job => now[`name-${job.id}`])),
    later('next', planned, steps.map(([, value, tone, fade], i) => {
      const from = G.sum(steps.slice(0, i), step => step[1]) * long + i * 3
      return [G.box(from, top, value * long, thick, { fill: tone, fade }), fade < 1 && G.box(from + 1, top + 1, value * long - 2, thick - 2, { fill: 'none', line: tone, size: 2 })]
    })),
    later('told', planned + 0.9, [
      steps.map(([name, value, tone, fade], i) => {
        const y = top + thick + 28 + i * row
        return [G.box(0, y - 12, 13, 13, { fill: tone, fade }), G.text(22, y, name, { size: 16, weight: 700 }), G.text(w, y, money(value), { size: 16, weight: 600, at: 'end' })]
      }),
      G.text(0, end, 'Next week, same ships', { size: 16, weight: 800 }),
      G.text(0, end + 19, 'projected', { size: 14, tone: 'soft' }),
      G.text(w, end + 6, total, { size: 26, weight: 800, tone: 'build', at: 'end' }),
    ]),
  ] }
}

export const compose = (w, theme) => {
  const view = { w, narrow: w < 560, wide: w >= 900, id: 'push' }, { high, body } = (view.narrow ? tall : wide)(view)
  const edge = 4, box = [-edge, -edge, w + edge * 2, Math.ceil(high) + edge * 2]
  const drawing = G.h`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${box.join(' ')}" width="${box[2]}" height="${box[3]}"><style>:root { --trade: ${tones.trade[theme]} }
${G.raw(motion(push.ships(1, view)))}</style><rect x="${box[0]}" y="${box[1]}" width="${box[2]}" height="${box[3]}" fill="var(--ground)"/>${body}</svg>`
  return String(drawing)
    .replace(/<rect[^>]*data-tap[^>]*\/>/g, '')
    .replace(/ (data-k|aria-hidden)="[^"]*"| opacity="1"/g, '')
    .replace(/="var\(--([a-z-]+)\)"/g, (_, name) => `="${tones[name][theme]}"`)
}

export const stills = [
  ['week', 900, 'light'],
  ['week-dark', 900, 'dark'],
  ['week-phone', 360, 'light'],
  ['week-phone-dark', 360, 'dark'],
]
export const mark = text => createHash('sha256').update(text).digest('hex').slice(0, 16)

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const folder = beside('../../img/')
  mkdirSync(folder, { recursive: true })
  for (const [name, w, theme] of stills) {
    const drawing = compose(w, theme)
    const outlined = execFileSync('python3', [beside('outline.py')], { input: drawing, encoding: 'utf8', maxBuffer: 1 << 26 })
    writeFileSync(`${folder}${name}.svg`, outlined.replace('<svg ', `<svg data-of="${mark(drawing)}" `))
    console.log(`${name}.svg ${Math.round(outlined.length / 1024)} KB`)
  }
}
