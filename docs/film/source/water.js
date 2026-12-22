import { faction } from './faction.js'
import { amount } from './ledger.js'
import { dive, half, high, seats, slabAt } from './row.js'
import { onPage } from './sheet.js'
import { track } from './track.js'
import { unit } from './map.js'
import { drawRail } from './rail.js'
import { day, night } from './tone.js'
import { ceil, ease, ramp, range, scale, span } from './math.js'

const { from, to, units, price } = faction.water
const near = half / unit, back = 26, cut = 11, aside = 19
const [start, goal] = [seats[from], seats[to]]
const turns = [[start, near], [start - aside, near], [start - aside - back + near, back], [goal + cut, back], [goal, back - cut], [goal, near]]
const path = track(turns.map(([u, v]) => onPage(u, v).slice(0, 2)), 5 * unit)
const spot = lift => s => {
  const { x, y } = path.at(s)
  return [x, y, lift]
}

const each = 150
const drops = ceil(units / each)
const run = { from: 96.4, to: 98.0, long: 0.95 }
const leaves = n => run.from + n / (drops - 1) * (run.to - run.from - run.long)
const along = (n, t) => {
  const x = ramp(t, leaves(n), leaves(n) + run.long)
  return path.long * x * (1 + 0.35 * x * (1 - x) * (2 * x - 1))
}
const landed = t => range(drops).filter(n => t >= leaves(n) + run.long).length
const drunk = t => high * landed(t) / drops

export const slab = t => t < run.from || t > 116 ? null : t < dive.from ? { u: goal, low: 0, top: drunk(t) } : { ...slabAt(t), low: slabAt(t).top - high }

const print = { size: 1050, right: [1, 0, 0], up: [0, 1.9, 0], face: 'heavy', tone: day.ink }
const drawPrice = (t, brush) => {
  brush.write(`${amount(units * 100)} water`, onPage(66, 48, 6), { ...print, fade: span(t, 97.3, 99.35, 0.35, 0.3) })
  brush.write(`at ${amount(price, 2)}`, onPage(66, 27, 6), { ...print, fade: span(t, 98.1, 99.35, 0.3, 0.3) })
}

const size = 120
const dropAt = (n, t) => {
  const s = along(n, t)
  return s > 0 && s < path.long ? spot(size * (2 * ease(s, 0, 3 * size) - 1))(s) : null
}
const drawDrop = (at, brush) => at && brush.solid(at, [size, size, size], { bevel: size, tone: night.goods, shine: 0.8, glow: scale(night.goods, 0.45) })

export const drawWater = (t, brush) => {
  const front = along(0, t), dry = path.long * ease(t, 97.75, 98.5)
  drawPrice(t, brush)
  if (front > dry) drawRail(brush, spot(8), dry, front, { half: 32, tone: day.goods })
  range(drops).forEach(n => drawDrop(dropAt(n, t), brush))
}
