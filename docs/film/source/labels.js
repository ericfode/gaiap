import { jobs, water } from './ledger.js'
import { closing, dive, footOf, leaving, levelOf, row, seats, unknown, week } from './row.js'
import { seen } from './jobs.js'
import { counted, landings } from './plan.js'
import { onPage } from './sheet.js'
import { night } from './tone.js'
import { held, whole } from './total.js'
import { blend, ease, max, min, mix, scale, span } from './math.js'

const signed = centi => `${centi > 0 ? '+' : centi < 0 ? '\u2212' : ''}${whole(centi)}`

const front = { right: [1, 0, 0], up: [0, 0, 1], align: 0.5 }
const write = (brush, text, u, z, look) => {
  const [x, y] = onPage(u, 0)
  brush.write(text, [x, y - 8, z], { ...front, ...look })
}

const stands = { 'No job': 91.95, ...Object.fromEntries(week.map(({ name, from, long }) => [name, from + long])) }
const shuts = Object.fromEntries(closing.map(({ name, from }) => [name, from]))
const closed = (name, t) => shuts[name] ? ease(t, shuts[name], shuts[name] + 0.3) : 0
const lifted = (name, t) => name === water.from ? span(t, dive.from + 0.3, 100.25, 0.3, 0.25) : 0
const planned = (name, t) => landings[name] ? ease(t, landings[name][0] - 0.1, landings[name][0] + 0.1) : 0
const shown = (name, t) => (1 - closed(name, t)) * (1 - lifted(name, t))

const drawLabel = ({ name, z, out }, t, brush) => {
  const hung = ease(-z, 0, 200), u = seats[name] - hung, under = min(0, footOf(z)) - 120 * hung
  const fade = ease(out, 0.7, 1) * shown(name, t), tone = scale(night.ink, mix(0.3, 1, seen(name, t))), at = stands[name]
  write(brush, name, u, under - 440, { size: 320, face: 'bold', tone, fade })
  write(brush, signed(levelOf(name, max(held(t), at)) + counted(name, held(t))), u, under - 840, { size: 345, face: 'heavy', tone: blend(tone, night.soft, planned(name, t)), fade: fade * ease(t, at, at + 0.2) })
}

export const drawLabels = (t, brush) => {
  row(t).forEach(job => drawLabel(job, t, brush))
  drawLabel({ name: unknown, z: 0, out: ease(t, stands[unknown] - 0.25, stands[unknown]) * (1 - leaving(t)) }, t, brush)
}
