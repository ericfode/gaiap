import { faction } from './faction.js'
import { amount } from './ledger.js'
import { lights, parked } from './crowd.js'
import { siding, unit, world } from './map.js'
import { lamp, night } from './tone.js'
import { cos, ease, hypot, mix, PI, pulse, ramp, scale, sin, smooth, span } from './math.js'

const spot = (x, y, z = 40) => [...world(x, y), z]
const gate = [-10, -24], points = [-26, -24], dark = [3, -39]
const stamp = 54.8, caught = 56.62, thrown = 59.4

export const hero = lights.findIndex(({ kind, order }) => kind.name === 'unknown' && order === kind.count - 1)
export const arrives = 60.45

const run = parked(hero)
const wander = t => {
  const away = ease(t, 55.75, 56.6), back = ease(t, 57.4, 59.15)
  const x = mix(mix(-13, -16.5, away), points[0], back), y = mix(mix(-24, -36, away), points[1], back)
  return spot(x, y)
}
const heroAt = t => {
  if (t < thrown) return wander(t)
  const { x, y } = siding.at(run * smooth(ramp(t, thrown, arrives) ** 0.9))
  return [x, y, 40]
}

const flat = (brush, [x, y, z], angle, w, h, look) => brush.plate([x, y, z], [cos(angle) * w * unit, sin(angle) * w * unit, 0], [-sin(angle) * h * unit, cos(angle) * h * unit, 0], look)

const drawRefusal = (t, brush) => {
  const hit = ease(t, stamp - 0.14, stamp), gone = ease(t, 55.55, 55.95)
  if (!hit || gone === 1) return
  const size = mix(1.5, 1, hit) * 4.3, look = { edge: 0, fade: hit * (1 - gone) }
  flat(brush, spot(...gate), 0, size, size, { corner: 1e6, fill: scale(night.short, 1.1), ...look })
  flat(brush, spot(...gate, 60), 0, size * 0.62, size * 0.15, { corner: size * 0.05 * unit, fill: night.ink, ...look })
}

const drawCatch = (t, brush) => {
  const near = ease(t, caught - 0.35, caught), fade = near * (1 - ease(t, 60.2, 60.7))
  if (!fade) return
  const r = mix(9, 2.7, near)
  flat(brush, heroAt(t), t * 0.8, r, r, { corner: 1e6, stroke: 0.42 * unit, dash: r * unit * PI / 8, gap: 0.58, line: scale(night.ink, 1.1), edge: fade })
}

const drawPoints = (t, brush) => {
  const seen = span(t, 57.6, 61.6, 0.5, 0.5), turned = ease(t, thrown - 0.16, thrown)
  if (seen) flat(brush, spot(...points, 50), PI / 2 * turned, 2.1, 0.5, { corner: 0.5 * unit, fill: scale(night.ink, 1 + pulse(t, thrown, 0.05, 0.5)), fade: seen })
}

const drawQuestion = (t, brush) => {
  const fade = span(t, 60.35, 63.2, 0.35, 0.8)
  if (!fade) return
  const right = [1, 0, 0], up = [0, 1, 0]
  const [x, y] = spot(-84.5, -76)
  brush.write('?', [x, y + 5 * unit, 40], { size: 13 * unit, right, up, face: 'heavy', tone: scale(night.ink, 1.05), fade })
  brush.write(`${amount(faction.unknown)} cr`, [x + 9 * unit, y + 5.2 * unit, 40], { size: 5 * unit, right, up, face: 'bold', tone: night.ink, fade })
}

const nowhere = t => {
  const x = ease(t, 54.05, 54.72)
  return spot(mix(dark[0], gate[0] + 3.4, x), mix(dark[1], gate[1] - 4.2, x))
}
const tries = t => span(t, 53.95, 55.35, 0.35, 0.5)
const shines = t => t < 55.6 ? 0 : (1 - 0.94 * ease(t, 55.95, 56.45) + 0.94 * ease(t, caught - 0.25, caught)) * ease(t, 55.6, 55.8)

export const covers = (t, x, y) => {
  if (t < stamp - 0.14 || t > 55.9) return false
  const [gx, gy] = spot(...gate)
  return hypot(x - gx, y - gy) < 4.6 * unit
}

export const drawSiding = (t, brush) => {
  if (t < 53.5 || t > 63.4) return
  if (tries(t)) brush.pool([...nowhere(t).slice(0, 2), 2], 26 * unit, lamp, 2.6 * tries(t), 2.6 * unit, 2 * unit)
  if (shines(t)) brush.pool([...heroAt(t).slice(0, 2), 2], 26 * unit, lamp, 2.6 * shines(t) * (1 - ease(t, 62, 63)), 2.6 * unit, 2 * unit)
  drawPoints(t, brush)
  drawRefusal(t, brush)
  drawCatch(t, brush)
  drawQuestion(t, brush)
}

export const lightSiding = (from, to, brush) => {
  const show = (at, gain) => gain > 0 && brush.spark(...at(from), ...at(to), lamp, 26 * gain, 80)
  if (from > 53.9 && from < 55.4) show(nowhere, tries(from))
  if (from > 55.6 && from < arrives + 0.8) show(heroAt, shines(from) * (1 - ease(from, arrives, arrives + 0.8)))
}
