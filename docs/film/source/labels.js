import { amount, jobs, water } from './ledger.js'
import { counted } from './plan.js'
import { faction } from './faction.js'
import { footOf, levelOf, row, seats } from './row.js'
import { slab } from './water.js'
import { seen } from './jobs.js'
import { onPage } from './sheet.js'
import { night } from './tone.js'
import { abs, ease, min, mix, round, scale, span, sum } from './math.js'

const signed = centi => `${centi > 0 ? '+' : centi < 0 ? '\u2212' : ''}${amount(abs(centi), 2)}`

const { from, to } = faction.water
const front = { right: [1, 0, 0], up: [0, 0, 1], align: 0.5 }
const write = (brush, text, u, z, look) => {
  const [x, y] = onPage(u, 0)
  brush.write(text, [x, y - 8, z], { ...front, ...look })
}

const under = ({ name, z }, t) => name === from && t > 98.9 ? min(0, slab(t).low) * (1 - ease(t, 101.5, 102.3)) : min(0, footOf(z)) - 120 * ease(-z, 0, 200)
const { close, idle, room } = faction.plan
const every = jobs.map(({ name }) => name), deepest = every.at(-1)
const shows = [
  { first: 0, last: 92.05, names: every }, { first: 93.1, last: 94.1, names: [deepest] }, { first: 94.1, last: 95.1, names: every },
  { first: 95.1, last: 98.5, names: [from] }, { first: 98.95, last: 101.6, names: [from] }, { first: 95.1, last: 98.0, names: [to] }, { first: 98.75, last: 101.6, names: [to] },
  { first: 102.05, last: 103.7, names: close }, { first: 104.85, last: 107.6, names: [...room, idle].map(({ name }) => name) },
]
const shown = (name, t) => sum(shows.filter(({ names }) => names.includes(name)), ({ first, last }) => ease(t, first, first + 0.35) - ease(t, last, last + 0.35))

const drawName = (job, t, brush) => write(brush, job.name, job.u, under(job, t) - 460, {
  size: 330, face: 'bold', tone: scale(night.ink, mix(0.35, 1, seen(job.name, t))), fade: ease(job.out, 0.7, 1) * shown(job.name, t),
})

const figures = [
  { name: 'Exchange', first: 94.2, last: 95.25 }, { name: 'Outer run', first: 93.65, last: 95.25 },
  { name: from, first: 95.3, last: 98.8 }, { name: to, first: 97.1, last: 98.2 },
  { name: to, first: 98.75, last: 99.7, tone: night.goods, centi: -water.worth }, { name: from, first: 99.0, last: 99.75, tone: night.goods, centi: water.worth },
  { name: from, first: 99.8, last: 101.6 }, { name: to, first: 99.8, last: 101.6 },
  { name: 'Vega', first: 102.1, last: 103.8 }, { name: 'Outer run', first: 102.1, last: 103.95 },
  ...room.map(({ name }) => ({ name, first: 105.0, last: 107.95, note: 'projected' })),
]
const drawFigure = ({ name, first, last, tone = night.ink, centi, note }, t, list, brush) => {
  const fade = span(t, first, last, 0.25, 0.2), job = list.find(job => job.name === name), z = under(job, t)
  if (!fade) return
  write(brush, signed(centi ?? round(levelOf(name, t) + counted(name, t))), seats[name], z - 900, { size: 400, face: 'heavy', even: Boolean(note), tone, fade })
  if (note) write(brush, note, seats[name], z - 1290, { size: 300, face: 'bold', tone: night.soft, fade: fade * ease(t, first + 0.2, first + 0.6) })
}

export const drawLabels = (t, brush) => {
  const list = row(t)
  list.forEach(job => drawName(job, t, brush))
  figures.forEach(figure => drawFigure(figure, t, list, brush))
}
