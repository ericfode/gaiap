import { black, dark, lamp, night } from './tone.js'
import { said, says } from './clock.js'
import { station } from './faction.js'
import { till } from './ledger.js'
import { track } from './track.js'
import { painted } from './writing.js'
import { abs, blend, clamp, cos, ease, exp, max, min, mix, pow, ramp, range, scale, sin, span, sqrt } from './math.js'

const ring = { x: -9, y: 0, r: 6.4 }
const lineHalf = 0.36
const floorZ = 0.16

const gate = ring.y - ring.r
export const trunk = track([[ring.x - 50, -112], [ring.x, -62], [ring.x, gate]], 16)
const branches = [
  trunk,
  track([[ring.x + 30, -96], [ring.x + 30, -72], [ring.x, -42], [ring.x, gate]], 8),
  track([[ring.x - 30, -84], [ring.x - 30, -58], [ring.x, -28], [ring.x, gate]], 8),
  track([[ring.x + 42, -62], [ring.x + 30, -50], [ring.x, -20], [ring.x, gate]], 8),
]

const depart = says('water')
const arrive = 10.22
const lift = x => x * x * x * x * (x * x - 3 * x + 2.5)
const glide = (x, a, b) => {
  const whole = 1 - a / 2 - b / 2
  if (x < a) return a * lift(x / a) / whole
  if (x > 1 - b) return 1 - b * lift((1 - x) / b) / whole
  return (x - a / 2) / whole
}
export const ride = t => trunk.long * glide(ramp(t, depart, arrive), 0.36, 0.1)

const joined = says('till', 1)
const others = till.cameIn - 1
const landing = k => k ? joined + 0.03 + (k - 1) * (said('till') - joined - 0.05) / (others - 1) : arrive

const seat = k => {
  const r = 0.74 * sqrt(k + 0.35), a = k * 2.399963
  return [ring.x + cos(a) * r, ring.y + sin(a) * r]
}

const coming = (k, t) => {
  const path = branches[k % 4]
  const s = k ? path.long - 44 * (landing(k) - t) : ride(t)
  if (s < 0) return null
  const { x, y } = path.at(min(s, path.long))
  return [x, y, floorZ]
}

export const tile = k => [k + 0.5, 2.7]
export const body = 0.9
export const flank = 0.28
export const risen = t => ease(t, 17.35, 19.15)
const leaves = k => 12.3 + k * 0.011
const settles = k => leaves(k) + 0.75

const credit = (k, t) => {
  if (t < landing(k)) return coming(k, t)
  const [sx, sy] = seat(k)
  if (t < landing(k) + 0.5) {
    const { x, y } = branches[k % 4].at(1e9)
    const w = ease(t, landing(k) - 0.02, landing(k) + 0.5)
    return [mix(x, sx, w), mix(gate, sy, w), floorZ]
  }
  const [tx, ty] = tile(k), w = ease(t, leaves(k), settles(k))
  return [mix(sx, tx, w), mix(sy, ty, w), floorZ]
}

const calls = [0.3, 0.46, 0.7, 0.86].map(k => k * trunk.long)

const ribbonAlong = (brush, path, from, to, look, half = lineHalf) => {
  const cuts = path.cuts(max(from, 0), min(to, path.long), 6)
  for (let i = 1; i < cuts.length; i++) {
    const a = path.at(cuts[i - 1] + 1e-7), b = path.at(cuts[i] - 1e-7)
    brush.ribbon([a.x, a.y, 0.01], [b.x, b.y, 0.01], [-a.dy, a.dx, 0], [-b.dy, b.dx, 0], look(cuts[i - 1]), look(cuts[i]), { half, start: cuts[i - 1], end: cuts[i] })
  }
}

const drawRide = (t, brush) => {
  const fade = 1 - ease(t, 17.4, 19)
  if (fade <= 0) return
  const heads = branches.map((path, g) => g ? min(path.long, path.long - 44 * (landing(g) - t)) : ride(t))
  heads.forEach((head, g) => {
    if (head <= 0) return
    const fresh = 1 - ease(t, landing(g) - 0.1, landing(g) + 0.7)
    const hot = s => 0.62 + 2.2 * exp(-(head - s) / 1.6) * fresh - 0.3 * (1 - exp(-(head - s) / 14)) * fresh
    ribbonAlong(brush, branches[g], 0, head, s => [...scale(night.trade, hot(s)), fade])
  })
  calls.forEach(s => {
    const { x, y } = trunk.at(s), on = ease(ride(t), s - 26, s - 6) * (1 - ease(t, 10.6, 11.4))
    if (on) brush.plate([x, y, 0.03], [0.62, 0, 0], [0, 0.62, 0], { corner: 9, fill: scale(night.ink, 0.55 + 1.6 * exp(-(((ride(t) - s) / 2.5) ** 2))), fade: on })
  })
}

const drawRing = (t, brush) => {
  const seen = ease(t, 8.6, 10) * (1 - ease(t, 17.4, 18.8))
  if (!seen) return
  const kick = range(till.cameIn).reduce((all, k) => all + (t > landing(k) ? exp(-(t - landing(k)) * 9) : 0), 0)
  const look = { corner: 99, stroke: 1, line: scale(night.ink, 0.92 + min(kick, 2) * 0.25), edge: seen, fill: night.ground, fade: 0.6 * seen }
  brush.plate([ring.x, ring.y, 0.02], [ring.r + 0.5, 0, 0], [0, ring.r + 0.5, 0], look)
}

const guests = says('onestation', 1)
const drawAgain = (t, brush, camera) => {
  const seen = span(t, 33.5, 36.4, 0.8, 0.9)
  if (!seen) return
  const half = max(lineHalf, camera.focus * 0.0018)
  branches.forEach(path => ribbonAlong(brush, path, 0, path.long, () => [...scale(night.trade, 0.7), seen], half))
  brush.plate([ring.x, ring.y, 0.02], [ring.r + half, 0, 0], [0, ring.r + half, 0], { corner: 1e6, stroke: half * 2, line: night.ink, edge: seen, fill: night.ground, fade: seen })
}

const lightGuests = (t, brush, camera) => {
  if (t < 34 || t > 39) return
  branches.forEach((path, j) => {
    const { x, y } = path.at(0), gain = 22 * ease(t, guests + j * 0.13, guests + j * 0.13 + 0.25) * (1 - ease(t, 36.6, 38.4))
    brush.spark(x, y, 0.2, x, y, 0.2, lamp, gain, camera.focus * 0.0036)
  })
}

const counted = t => range(till.cameIn).filter(k => t >= landing(k)).length

const drawWords = (t, brush, camera) => {
  const start = [0, 0, 0.42]
  brush.label(camera, '1 cr', coming(0, t) ?? start, { size: 84, dx: 52, dy: -30, tone: night.ink, face: 'bold', fade: span(t, 3.0, 6.6, 0.5, 0.9) })
  const shown = span(t, 10.3, 12.9, 0.3, 0.35)
  brush.label(camera, `${station.name}, cash`, [ring.x + ring.r + 1.6, ring.y, 0], { size: 60, dy: 146, tone: night.soft, fade: shown })
  if (counted(t)) brush.label(camera, `${counted(t)} cr`, [ring.x + ring.r + 1.6, ring.y, 0], { size: 150, dy: 0, face: 'heavy', even: true, tone: night.ink, fade: shown * ease(t, arrive, arrive + 0.2) })
}

const drawPools = (t, brush) => {
  const count = clamp((t - landing(1)) / 1.3) * 51
  const spot = coming(0, t)
  const glow = ease(t, 1.2, 2.8) * (1 - ease(t, arrive, arrive + 0.8))
  if (t < arrive + 1) brush.pool([spot[0], spot[1], 0], 30, lamp, 0.75 * glow, 1.9, 2, ease(t, 5.3, 6.6))
  if (count > 0) brush.pool([ring.x, ring.y, 0], 40, lamp, 0.5 * ramp(count, 0, 40) * (1 - ease(t, 12.3, 13.4)), 7, 2)
}

const block = (j, t) => {
  const lands = 13.0 + j * 0.34
  const w = 1 - pow(1 - ramp(t, lands - 0.95, lands), 3)
  return mix(74 + j * 6, 0, w)
}

export const slide = (from, to) => max(...range(station.units).map(j => abs(block(j, to) - block(j, from))))

const tileTone = (k, shines) => k < till.used ? scale(night.ink, mix(0.8, 0.34, shines)) : scale(blend(night.ink, lamp, shines), mix(0.8, 3.2, shines))

export const drawSeam = (brush, k, y, wide, thick, fade) => {
  const look = { fill: night.ground, fade }
  brush.plate([k, y, 0.03], [0.06, 0, 0], [0, wide, 0], look)
  brush.plate([k, y - wide - 0.03, -thick / 2], [0.06, 0, 0], [0, 0, thick / 2], look)
}

const drawTiles = (t, brush, shines) => {
  const tiles = range(till.cameIn).map(k => ({ k, at: tile(k), wide: 2 * ease(t, settles(k) - 0.3, settles(k) + 0.25), tone: tileTone(k, shines) })).filter(({ wide }) => wide > 0.1)
  tiles.forEach(({ at: [x, y], wide, tone }) => brush.solid([x, y, -body / 2], [0.5, wide, body / 2], { corner: 0.04, bevel: 0.04, tone: black, glow: scale(tone, flank) }))
  tiles.forEach(({ at: [x, y], wide, tone }) => brush.plate([x, y, 0.02], [0.5, 0, 0], [0, wide, 0], { fill: tone, fade: 1 }))
  tiles.forEach(({ k, at: [, y], wide }) => k && drawSeam(brush, k, y, wide, body, 1))
}

const drawUnits = (t, brush, shines) => {
  const half = station.cost / 2 - 0.16, spots = range(station.units).map(j => block(j, t) + (j + 0.5) * station.cost)
  const seen = ease(t, 12.2, 12.6) * (1 - ease(t, 17.4, 18.2)), top = -14 * ease(t, 17.4, 18.6), tone = scale(night.goods, mix(0.9, 0.5, shines))
  spots.forEach(x => brush.solid([x, -2.7, top - body / 2], [half, 2, body / 2], { corner: 0.5, bevel: 0.04, tone: black, glow: blend(dark, scale(tone, flank), seen) }))
  spots.forEach(x => brush.plate([x, -2.7, top + 0.02], [half, 0, 0], [0, 2, 0], { corner: 0.5, fill: tone, fade: seen }))
  spots.forEach(x => brush.write(`${station.cost}`, [x, -4.1, top + 0.04], { size: 3.9, right: [1, 0, 0], up: [0, 1, 0], fade: seen, ...painted }))
}

const drawFloor = (t, brush, shines) => {
  const out = 1 - ease(t, 17.4, 18)
  if (!out) return
  const pool = (x, y, tone, gain) => brush.pool([x, y, 0], 36, tone, gain * out, 6, 2)
  range(4).forEach(j => pool((j + 0.5) * 13, 2.7, night.ink, 0.3 * ease(t, settles(j * 13) - 0.4, settles(j * 13) + 0.4) * mix(1, 0.4, shines)))
  range(station.units).forEach(j => pool(block(j, t) + (j + 0.5) * station.cost, -2.7, night.goods, 0.45 * ease(t, 12.2, 12.6) * mix(1, 0.5, shines)))
  pool((till.used + till.cameIn) / 2, 2.7, lamp, 1.1 * shines)
}

const drawBars = (t, brush, camera) => {
  if (t < 12.2 || t > 18.2) return
  const shines = ease(t, says('twelve', 2) - 0.1, says('twelve', 2) + 0.35)
  drawFloor(t, brush, shines)
  if (!risen(t)) drawTiles(t, brush, shines)
  drawUnits(t, brush, shines)
  brush.label(camera, `${till.cameIn} cr`, [0, 5, 0], { size: 104, dy: 36, face: 'heavy', tone: night.ink, fade: span(t, 13.1, 15.4, 0.5, 0.4) })
  brush.label(camera, `Water used, ${till.used} cr`, [0, -5, 0], { size: 74, dy: -84, tone: night.goods, fade: span(t, 13.5, 15.95, 0.5, 0.5) })
  brush.label(camera, `${till.earned} cr earned`, [till.used, 5, 0], { size: 104, dy: 36, face: 'heavy', tone: night.ink, fade: shines * (1 - ease(t, 17.2, 17.8)) })
}

export const drawStation = (t, brush, camera) => {
  drawPools(t, brush)
  drawRide(t, brush)
  drawRing(t, brush)
  drawBars(t, brush, camera)
  drawAgain(t, brush, camera)
  brush.through(() => drawWords(t, brush, camera))
}

const depths = range(32).map(i => i / 32)
const mirror = (p, q, gain, brush) => depths.forEach(x => {
  const z = -0.06 - 2.1 * x
  brush.spark(p[0], p[1], z, q[0], q[1], z, lamp, gain * (1 - x) ** 4, 0.12 + 0.16 * x)
})

export const lightStation = (a, b, brush, camera) => {
  const born = ease(a, 1.2, 2.8)
  lightGuests(a, brush, camera)
  for (let k = 0; k < till.cameIn; k++) {
    const p = credit(k, a), q = credit(k, b)
    if (!p || !q) continue
    const tiled = ease(a, settles(k) - 0.3, settles(k) + 0.25)
    const gain = 26 * (k ? 0.5 : 1) * (k ? 1 : born) * (1 - tiled)
    if (gain <= 0) continue
    brush.spark(p[0], p[1], p[2], q[0], q[1], q[2], lamp, gain, 0.13)
    mirror(p, q, gain * 0.005, brush)
  }
}
