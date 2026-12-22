import { faction } from './faction.js'
import { amount } from './ledger.js'
import { routes, unit, world } from './map.js'
import { lamp, night } from './tone.js'
import { bend, folds, hinge, page, turned } from './sheet.js'
import { blend, chance, ease, floor, max, mix, pow, ramp, smooth, span } from './math.js'

const vega = faction.routes.find(route => route.name === 'Vega')
const spent = vega.spent / 100, back = vega.returned / 100, missing = spent - back
const path = routes.Vega
const rows = 12, pitch = 0.12 * unit
const lane = 0.86 * unit
const [end, level] = world(116, -84)
const reach = 4 * unit
const start = end - reach - spent / rows * pitch

const slow = (t, from, to) => 1 - pow(1 - ramp(t, from, to), 2.2)
const leave = t => 128 * unit * (1 - slow(t, 75.7, 77.8))
const come = t => 100 * unit * (1 - slow(t, 78.1, 79.3))

const brink = world(0, -page[1])[1]
const spout = world(103, 0)[0]
const loosens = n => 79.3 + 0.95 * pow(n / missing, 0.9) + chance(n, 40) * 0.1
const slide = 0.55

const outward = (n, t, p) => {
  const s = path.long - reach - (floor(n / rows) + 0.5) * pitch - leave(t)
  if (s < 0) return false
  const { x, y, dx, dy } = path.at(s), side = lane + (n % rows - rows / 2 + 0.5) * pitch
  p[0] = x - dy * side
  p[1] = y + dx * side
  p[2] = 0.1 * unit
  return true
}

const homeward = (n, t, p) => {
  p[0] = start + (floor(n / rows) + 0.5) * pitch + come(t)
  p[1] = level - lane + (n % rows - rows / 2 + 0.5) * pitch
  p[2] = 0.1 * unit
  return p[0] < start + (spent / rows + 25) * pitch
}

const falling = (n, t, p) => {
  if (!outward(n, t, p)) return false
  const from = loosens(n), x = ramp(t, from, from + slide), late = max(0, t - from - slide)
  if (!x) return true
  p[0] = mix(p[0], spout + (chance(n, 41) - 0.5) * unit, smooth(pow(x, 0.8)))
  p[1] = mix(p[1], brink - 0.2 * unit, pow(x, 1.7)) - late * 18 * unit * (0.8 + 0.4 * chance(n, 42))
  p[2] -= late * late * 150 * unit
  return late < 0.9
}

const a = [0, 0, 0], b = [0, 0, 0]
const put = (move, n, from, to, brush, camera, gain, tone) => {
  if (!move(n, from, a) || !move(n, to, b)) return
  if (a[0] > hinge && turned(from, camera.eye)) return
  const p = bend(from)(a), q = bend(to)(b)
  brush.spark(p[0], p[1], p[2], q[0], q[1], q[2], tone, gain, 5.6)
}

export const lightRoute = (from, to, brush, camera) => {
  if (from >= folds[0][1]) return
  const burnt = ease(from, 77.9, 78.9), ash = blend(lamp, night.soft, burnt)
  for (let n = 0; n < missing; n++) put(falling, n, from, to, brush, camera, 5, lamp)
  for (let n = missing; n < spent; n++) put(outward, n, from, to, brush, camera, mix(5, 0.7, burnt), ash)
  if (from > 78.05) for (let n = 0; n < back; n++) put(homeward, n, from, to, brush, camera, 5, lamp)
}

const near = 5.4 * unit, far = 6.6 * unit
const words = [
  { text: vega.name, size: near, x: end + 4.8 * unit, side: 0, z: -near * 0.35, from: 76.3 },
  { text: `${amount(vega.spent)} out`, size: far, x: start + 3.3 * unit, side: 2.2, z: 1.1 * unit, from: 76.5 },
  { text: `${amount(vega.returned)} home`, size: far, x: start + 3.3 * unit, side: -2.2, z: -far * 0.92, from: 78.45 },
  { text: `${amount(vega.spent - vega.returned)} gone`, size: near, x: start + back / rows * pitch, side: 2.2, z: 1.1 * unit, from: 79.3 },
]

export const drawRoute = (t, brush) => brush.through(() => words.forEach(({ text, size, x, side, z, from }) => {
  brush.write(text, bend(t)([x, level + side * unit, z]), { size, right: [1, 0, 0], up: [0, 0, 1], tone: night.ink, fade: span(t, from, 81.25, 0.3, 0.25) })
}))
