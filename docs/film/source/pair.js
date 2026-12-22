import { amount, planned, week } from './ledger.js'
import { drawGlass } from './glass.js'
import { grain } from './row.js'
import { fromPaper, thickEnough } from './rising.js'
import { onPage } from './sheet.js'
import { faction } from './faction.js'
import { unit } from './map.js'
import { night } from './tone.js'
import { ease, min, mix, pow, ramp, round, smooth, span, sum } from './math.js'

const across = 9, back = 5, rise = grain / (across * back * faction.light)
const wide = across * grain / 2, deep = back * grain / 2
const tall = week * rise, times = planned / week
const side = deep / unit, edge = wide / unit, [here, there] = [66, 94]
const from = 108.16, stands = 108.3
const steps = [[108.36, 108.7], [108.8, 109.1], [109.2, 109.5], [109.6, 109.9], [109.9, 110.05]]

const gone = [112.0, 112.5]
const stays = t => 1 - ease(t, ...gone)
const risen = t => tall * smooth(pow(ramp(t, from, stands), 0.72)) * stays(t)
const solid = t => ({ at: onPage(here, side, risen(t) / 2 + 2), half: [wide, deep, risen(t) / 2] })
export const lying = t => t > from && t < gone[1] ? [solid(t)].filter(thickEnough) : []

const storeys = steps.map((when, k) => ({ low: k, high: min(k + 1, times), when }))
export const grown = t => week * sum(storeys, ({ low, high, when }) => (high - low) * ease(t, ...when))
export const solidAt = t => risen(t) / rise

const drawStorey = ({ low, high, when }, t, brush) => {
  const w = ease(t, ...when), u = low ? there : mix(here, there, w), h = (high - low) * tall / 2 * (low ? w : 1)
  if (w) drawGlass(brush, onPage(u, side, low * tall + h + 2), [wide - 4, deep - 4, h], night.trade, ease(w, 0, 0.3) * stays(t), { stroke: 26, fill: 0.16 })
}

const front = { right: [1, 0, 0], up: [0, 0, 1] }
const whole = centi => amount(round(centi / 100) * 100)
const write = (brush, name, centi, u, { tone, ...look }) => {
  brush.write(name, onPage(u, -0.1, -720), { ...front, size: 560, face: 'bold', tone: night.ink, ...look })
  brush.write(whole(centi), onPage(u, -0.1, -1740), { ...front, size: 1240, face: 'heavy', tone, ...look })
}
const drawWords = (t, brush) => {
  write(brush, 'Earned this week', week, here + edge, { align: 1, tone: night.ink, fade: span(t, 108.3, 112.3, 0.3, 0.3) })
  write(brush, 'Projected', planned, there - edge, { tone: night.soft, fade: span(t, 109.75, 112.3, 0.3, 0.3) })
}

export const drawPair = (t, brush) => {
  const block = solid(t), first = [0, 0, (tall - risen(t)) / grain]
  if (thickEnough(block)) brush.grains(block.at, block.half, { grain, first, ...fromPaper(block, night.trade, 0.14) })
  storeys.forEach(storey => drawStorey(storey, t, brush))
  drawWords(t, brush)
}
