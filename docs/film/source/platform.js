import { dark, lamp, night } from './tone.js'
import { station } from './faction.js'
import { till } from './ledger.js'
import { add, blend, ease, exp, max, min, mix, PI, range, scale, sin, smooth, span } from './math.js'
import { body, drawSeam, flank, risen, tile } from './station.js'
import { painted } from './writing.js'

const slab = { deep: 4.4, thick: 3 }
const wagon = station.tomorrow
const wheel = 1.05
const bed = wheel * 2 + 0.25
const high = 6.4
const rides = 2.5
const front = -slab.deep

const counts = [21.31, 22.76, 24.21, 25.66]
const pace = wagon / (counts[1] - counts[0])
const brakes = 2 * (till.needed - 3.5 * wagon) / pace
const tail = t => {
  const since = t - counts[0], left = min(max(t - counts[3], 0), brakes)
  if (since < 0) return wagon / 2 + pace * since - 9 * since * since
  return left ? 3.5 * wagon + pace * left * (1 - left / brakes / 2) : wagon / 2 + pace * since
}
const enters = 19.4

export const walls = t => {
  if (!risen(t) || t > 37) return []
  const list = [{ at: [till.cameIn / 2, 0, -slab.thick / 2], half: [till.cameIn / 2, slab.deep, slab.thick / 2] }]
  range(station.units).forEach(j => {
    const x = tail(t) - (j + 0.5) * wagon
    if (x > -14) list.push({ at: [x, 0, bed + high / 2], half: [wagon / 2 - 0.35, rides, high / 2] })
  })
  return list
}

const drawSlab = (t, brush) => {
  const w = risen(t), still = 1 - ease(t, 17.6, 18.7)
  const thick = mix(body, slab.thick, w), deep = mix(2, slab.deep, w), y = mix(tile(0)[1], 0, w)
  const parts = [[0, till.used, scale(night.soft, 0.3), scale(night.ink, 0.34)], [till.used, till.cameIn, scale(night.ink, 0.75), scale(lamp, 3.2)]]
  parts.forEach(([from, to, tone, was]) => brush.solid([(from + to) / 2, y, -thick / 2], [(to - from) / 2, deep, thick / 2], {
    corner: mix(0.04, 0.2, w), bevel: mix(0.04, 0.08, w), tone: scale(tone, w), glow: scale(was, flank * still), shine: 0.1 * w,
  }))
  parts.forEach(([from, to, , was]) => brush.plate([(from + to) / 2, y, 0.02], [(to - from) / 2, 0, 0], [0, deep, 0], { fill: was, fade: still }))
  range(till.cameIn - 1, 1).forEach(k => drawSeam(brush, k, y, deep, thick, still))
}

const drawRails = (t, brush) => {
  const long = till.cameIn * ease(t, 18.2, 19.3)
  if (long > 0.1) for (const y of [-1.5, 1.5]) brush.solid([long / 2, y, 0.08], [long / 2, 0.14, 0.1], { bevel: 0.03, tone: scale(night.trade, 0.8) })
}

const drawPylon = (t, brush) => {
  const w = ease(t, 27.1, 28.8) * (1 - ease(t, 33.4, 34.3))
  if (!w) return
  const x = till.cameIn - 5, hidden = scale(dark, 1 - w)
  brush.solid([x, 0, -slab.thick - 260], [2.2, 2.2, 260], { corner: 0.3, bevel: 0.1, tone: scale(night.soft, 0.16 * w), glow: hidden })
  range(30).forEach(i => {
    const z = -slab.thick - 8 - i * 9
    const look = { bevel: 0.02, tone: scale(night.ground, w), glow: add(hidden, scale(lamp, 2.6 * w * exp(-i * 0.13))) }
    brush.solid([x + 2.24, 0, z], [0.06, 1.3, 0.16], look)
    brush.solid([x, -2.24, z], [1.3, 0.06, 0.16], look)
  })
}

const drawWagon = (x, brush) => {
  brush.solid([x, 0, bed + high / 2], [wagon / 2 - 0.35, rides, high / 2], { corner: 1.3, bevel: 0.22, axis: 1, tone: night.goods, shine: 0.12 })
  brush.solid([x, 0, bed - 0.15], [wagon / 2 - 1.2, rides - 0.5, 0.35], { corner: 0.2, bevel: 0.08, axis: 1, tone: scale(night.rule, 0.6) })
  for (const side of [-1, 1]) for (const end of [-1, 1]) {
    const at = [x + end * (wagon / 2 - 2.6), side * 1.7, wheel + 0.18]
    brush.solid(at, [wheel, 0.3, wheel], { corner: wheel, bevel: 0.1, axis: 1, tone: scale(night.ink, 0.62), shine: 0.2 })
    brush.solid([at[0], at[1] + side * 0.18, at[2]], [wheel * 0.42, 0.3, wheel * 0.42], { corner: wheel, bevel: 0.05, axis: 1, tone: night.ground })
  }
  const face = [x, -rides - 0.02, bed + high / 2]
  brush.write(`${station.tomorrow}`, [face[0], face[1], face[2] - 1.35], { size: 3.9, right: [1, 0, 0], up: [0, 0, 1], ...painted })
}

const drawTrain = (t, brush) => {
  if (t < enters) return
  range(station.units).forEach(j => drawWagon(tail(t) - (j + 0.5) * wagon, brush))
}

const edge = k => [k + 0.5, front - 0.02, -0.55]
const drawEmpty = (t, brush) => {
  const w = ease(t, 29.4, 30.4) * (1 - ease(t, 33.6, 34.6))
  if (!w) return
  const look = { corner: 9, stroke: 0.09, dash: 0.36, gap: 0.6, line: scale(night.short, 1.4), edge: w }
  range(till.short, till.cameIn).forEach(k => brush.plate(edge(k), [0.36, 0, 0], [0, 0, 0.36], look))
}

const end = [till.cameIn, front, -slab.thick]
const sums = nose => [
  { text: `needs ${till.needed}`, at: [[nose - 0.5, 0, bed + high], [nose, 0, bed + high / 2]], drop: [44, 0], aside: [[150, 0, 1], [104, 130, 0]] },
  { text: `has ${till.cameIn}`, at: [end, end], drop: [-82, -110], aside: [[72, 0, 1], [104, -205, 1]] },
]
const drawSum = ({ text, at, drop, aside }, t, brush, camera) => {
  const fallen = ease(t, 27, 30.3), [size, dx, align] = blend(...aside, ease(t, 26.6, 29))
  brush.label(camera, text, blend(...at, fallen), { size, dx, dy: mix(...drop, fallen), align, face: 'heavy', even: true, tone: night.ink, fade: span(t, 26.3, 34.1, 0.6, 0.7) })
}

export const drawPlatform = (t, brush, camera) => {
  if (!risen(t)) return
  drawSlab(t, brush)
  drawRails(t, brush)
  drawPylon(t, brush)
  drawTrain(t, brush)
  drawEmpty(t, brush)
  const passed = counts.filter(at => t >= at).length
  brush.through(() => {
    if (passed) brush.label(camera, `${passed * wagon}`, [tail(t) - 0.5, 0, bed + high], { size: 150, dy: 44, align: 1, face: 'heavy', even: true, tone: night.ink, fade: span(t, 20, 26.9, 0.4, 0.6) })
    brush.label(camera, `${till.cameIn} cr`, end, { size: 72, dy: -82, align: 1, tone: night.ink, fade: span(t, 19.2, 26.3, 0.7, 0.4) })
    sums(tail(t)).forEach(sum => drawSum(sum, t, brush, camera))
    brush.label(camera, `${till.short} cr short`, [till.cameIn + 5, front, -0.55], { size: 118, dy: -36, face: 'heavy', tone: night.short, fade: span(t, 29.9, 34.1, 0.7, 0.7) })
  })
}

export const lightPlatform = (t, brush) => {
  const w = ease(t, 17.45, 18.9)
  if (!w) return
  range(till.cameIn).forEach(k => {
    const [x, y] = tile(k), to = edge(k)
    const p = [x, mix(y, to[1], w), mix(0.1, to[2], smooth(w)) + sin(w * PI) * 1.2]
    const gain = (k < till.used ? mix(6, 1.6, ease(t, 18, 20)) : 14) * ease(t, 17.45, 18) * (1 - ease(t, 34, 35.5))
    brush.spark(...p, ...p, lamp, gain, 0.16)
  })
}
