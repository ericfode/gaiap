import { faction } from './faction.js'
import { amount, resultOf, water } from './ledger.js'
import { dive, footOf, half, high, levelOf, rise, seats, slabAt, thick } from './row.js'
import { onPage } from './sheet.js'
import { unit } from './map.js'
import { seen } from './jobs.js'
import { drawUpright, upright } from './upright.js'
import { night } from './tone.js'
import { ceil, ease, ramp, range, scale, span } from './math.js'

const { from, to, units, price } = faction.water
const level = 2120, middle = (seats[from] + seats[to]) / 2
const topOf = centi => footOf(centi * rise) + thick + 60
const pathTo = centi => upright([seats[from], 0], [seats[to], topOf(centi)], level, { v: half / unit })
const path = pathTo(resultOf(to))

const each = 300
const drops = ceil(units / each)
const run = { from: 96.4, to: 98.0, long: 0.7 }
const leaves = n => run.from + n / (drops - 1) * (run.to - run.from - run.long)
const along = (n, t) => {
  const x = ramp(t, leaves(n), leaves(n) + run.long)
  return path.long * x * (1 + 0.35 * x * (1 - x) * (2 * x - 1))
}
export const beads = t => range(drops).map(n => along(n, t))
const landed = t => range(drops).filter(n => t >= leaves(n) + run.long).length
const drunk = t => high * landed(t) / drops

export const slab = t => t < run.from || t > 100.2 ? null : t < dive.from ? { u: seats[to], low: 0, top: drunk(t) } : { ...slabAt(t), low: slabAt(t).top - high }

const words = { right: [1, 0, 0], up: [0, 0, 1], align: 0.5, tone: night.ink }
const drawWords = (t, brush) => {
  brush.write(`${amount(units * 100)} water at ${amount(price, 2)} = ${amount(water.worth)}`, onPage(middle, 0, 1560), { ...words, size: 450, face: 'heavy', fade: span(t, 97.5, 101.3, 0.3, 0.2) })
  brush.write('what a stranger would charge', onPage(middle, 0, 1160), { ...words, size: 340, fade: span(t, 97.8, 101.3, 0.3, 0.2) })
  brush.write('water', onPage(middle, 0, level - 460), { ...words, size: 420, fade: span(t, 101.3, 104.4, 0.4, 0.4) * seen(from, t) })
}

const size = 105
const dropAt = (n, t) => {
  const s = along(n, t)
  return s > 0 && s < path.long ? path.at(s) : null
}
const drawDrop = (at, brush) => at && brush.solid(at, [size, size, size], { bevel: size, tone: night.goods, shine: 0.8, glow: scale(night.goods, 0.45) })

export const drawWater = (t, brush) => {
  const line = t < dive.from ? path : pathTo(levelOf(to, t)), front = t < dive.from ? along(0, t) : line.long
  if (front) drawUpright(brush, line, 0, front, night.goods, seen(from, t) * (1 - ease(t, 104.0, 104.4)))
  range(drops).forEach(n => drawDrop(dropAt(n, t), brush))
  drawWords(t, brush)
}
