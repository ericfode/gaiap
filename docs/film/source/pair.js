import { faction } from './faction.js'
import { amount, planned, week } from './ledger.js'
import { drawGlass } from './glass.js'
import { grain } from './row.js'
import { fromPaper, thickEnough } from './rising.js'
import { onPage } from './sheet.js'
import { night } from './tone.js'
import { ease, min, mix, pow, ramp, range, scale, smooth, span } from './math.js'

const side = 8, half = side * grain / 2
const tall = week / (side * side * faction.light) * grain, times = planned / week
const v = 50, [here, there] = [72, 88]
const from = 107.45, stands = 108.1
const steps = [[108.35, 108.675], [108.95, 109.25], [109.45, 109.825], [110.0, 110.4], [110.4, 110.62]]

const gone = [111.1, 111.65]
const stays = t => 1 - ease(t, ...gone)
const risen = t => tall * smooth(pow(ramp(t, from, stands), 0.72)) * stays(t)
const solid = t => ({ at: onPage(here, v, risen(t) / 2 + 2), half: [half, half, risen(t) / 2] })
export const lying = t => t > from && t < gone[1] ? [solid(t)].filter(thickEnough) : []

const glow = (u, h, gain) => ({ at: onPage(u, v - half / 100 - 2, h), tone: scale(night.trade, gain * h * h) })
export const shines = t => t > from && t < gone[1] ? [glow(here, 500, 0.5 * risen(t) / tall), glow(there, 1300, 0.7 * ease(t, 108.7, 110.6) * stays(t))] : []

const storeys = range(5).map(k => ({ low: k, high: min(k + 1, times), when: steps[k] }))
const drawStorey = ({ low, high, when }, t, brush) => {
  const w = ease(t, ...when), u = low ? there : mix(here, there, w), h = (high - low) * tall / 2 * (low ? w : 1)
  if (w) drawGlass(brush, onPage(u, v, low * tall + h + 2), [half - 4, half - 4, h], night.trade, ease(w, 0, 0.3) * stays(t), { stroke: 22, fill: 0.16 })
}

const front = { right: [1, 0, 0], up: [0, 0, 1] }
const write = (brush, text, u, z, look) => brush.write(text, onPage(u, v - half / 100, z), { ...front, tone: night.ink, ...look })
const drawWords = (t, brush) => {
  const now = span(t, 108.22, 111.35, 0.3, 0.25), then = span(t, 110.2, 111.35, 0.3, 0.25), left = here - half / 100 - 3, right = there + half / 100 + 3
  write(brush, 'This week', left, 470, { size: 300, face: 'bold', align: 1, fade: now })
  write(brush, amount(week, 2), left, 60, { size: 420, face: 'heavy', align: 1, fade: now })
  write(brush, 'projected', right, tall * times - 330, { size: 300, face: 'bold', fade: then })
  write(brush, amount(planned, 2), right, tall * times - 740, { size: 420, face: 'heavy', fade: then })
}

export const drawPair = (t, brush) => {
  const block = solid(t), first = [0, 0, (tall - risen(t)) / grain]
  if (thickEnough(block)) brush.grains(block.at, block.half, { grain, first, ...fromPaper(block, night.trade, 0.62) })
  storeys.forEach(storey => drawStorey(storey, t, brush))
  drawWords(t, brush)
}
