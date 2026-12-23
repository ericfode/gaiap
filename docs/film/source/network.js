import { along, arriving, count, kinds, lights, onLine, trails } from './crowd.js'
import { flash, greyed, loose, resting, riding, seen, threadAt, whereIs } from './journey.js'
import { drawTowers, mirrorTowers } from './towers.js'
import { arrives, covers, hero } from './siding.js'
import { veil } from './legend.js'
import { backwards, bend, facing, folds, hinge, turned } from './sheet.js'
import { away, centre, half, halts, loops, owners, siding, stops, unit, world } from './map.js'
import { lamp, night } from './tone.js'
import { says } from './clock.js'
import { abs, chance, ease, floor, max, min, mix, pulse, ramp, scale, sub } from './math.js'

const a = [0, 0, 0], b = [0, 0, 0]
const bins = 384
const paths = [...new Set(kinds.map(kind => kind.path))]
const rowOf = new Map(paths.map((path, row) => [path, row]))
const trace = new Float32Array(bins * paths.length)
const full = paths.map(path => kinds.reduce((all, kind) => kind.path === path ? all + kind.count : all, 0) / bins)

const bed = 0.2
const rings = Object.values(loops)
const laid = (path, k, t) => {
  const from = says('rule', 1) + 0.1 + 0.55 * (rings.includes(path) ? 0 : path === owners ? 1 - k / bins : k / bins)
  return bed * ease(t, from, from + 0.4)
}

const rowFor = Uint8Array.from(lights, ({ kind }) => rowOf.get(kind.path))
const room = bins + 12, dropped = new Float64Array(room * paths.length)
const wrap = first => {
  dropped[first + bins - 1] += dropped[first - 1]
  dropped[first] += dropped[first + bins]
  for (let k = 1; k <= 6; k++) {
    dropped[first - k] = dropped[first + bins - k]
    dropped[first + bins - 1 + k] = dropped[first + k - 1]
  }
}
const soften = (row, i) => {
  let all = 0
  for (let j = -5; j <= 5; j++) all += dropped[row * room + 6 + i + j] * (6 - abs(j))
  return all / 36
}
const mark = t => {
  dropped.fill(0)
  for (let id = 0; id < count; id++) {
    if (!riding(id, t)) continue
    const x = along(id, t) / lights[id].kind.path.long * bins - 0.5, i = floor(x), bright = 1 + flash(id, t) * 2.5
    const at = rowFor[id] * room + 6 + i
    dropped[at] += bright * (1 + i - x)
    dropped[at + 1] += bright * (x - i)
  }
  paths.forEach((path, row) => {
    if (rings.includes(path)) wrap(row * room + 6)
    for (let i = 0; i < bins; i++) trace[row * bins + i] = max(laid(path, i, t), min(1.6, soften(row, i) / full[row]))
  })
  return trace
}

const crossing = (path, cuts, x) => cuts.flatMap((s, i) => {
  if (!i) return [s]
  const a = path.at(cuts[i - 1] + 1e-4).x - x, b = path.at(s - 1e-4).x - x
  return a * b < 0 ? [mix(cuts[i - 1], s, a / (a - b)), s] : [s]
})
const marks = new Map(paths.map(path => [path, crossing(path, path.cuts(0, path.long, 40 * unit), hinge)]))

const drawLine = (path, [r, g, b, fade], look, brush, turn, size, off = 0) => {
  const cuts = marks.get(path), across = 1 / size
  const tone = s => [r, g, b, path === away ? fade * trails(s / path.long) : fade]
  const beside = ({ x, y, dx, dy }, d) => turn(look.bent && abs(x - hinge) < 1 ? [x, y + d / dx, 0] : [x - dy * d, y + dx * d, 0])
  for (let i = 1; i < cuts.length; i++) {
    const a = path.at(cuts[i - 1] + 1e-4), b = path.at(cuts[i] - 1e-4)
    const from = beside(a, off), to = beside(b, off)
    const side = sub(beside(a, off + across), from), other = sub(beside(b, off + across), to)
    brush.ribbon(from, to, side, other, tone(cuts[i - 1]), tone(cuts[i]), { half: half * size, start: cuts[i - 1] / path.long, end: cuts[i] / path.long, ...look })
  }
}

const lay = (brush, turn, x, y, z, w, h, look) => {
  const at = turn([x, y, z])
  brush.plate(at, sub(turn([x + w, y, z]), at), sub(turn([x, y + h, z]), at), look)
}

const drawStops = (t, brush, turn, size, fade = 1, gain = 1) => {
  const beat = pulse(t, says('rule', 2) + 0.12, 0.1, 0.9), seen = ease(t, 49.7, 50.5) * fade
  for (const { x, y, r } of stops) {
    const reach = r * unit * (1 + beat * 0.35)
    lay(brush, turn, x, y, 12, reach, reach, { corner: 1e6, stroke: 1.2 * unit * size, line: scale(night.ink, (0.9 + beat * 2.2) * gain), edge: seen, fill: night.ground, fade: seen })
  }
  for (const { x, y } of halts) lay(brush, turn, x, y, 12, 1.1 * unit, 1.1 * unit, { corner: 1e6, fill: scale(night.ink, (0.85 + beat * 2) * gain), fade: seen })
}

const drawDashes = (t, brush, turn, size, fade) => {
  const tone = [...scale(night.ink, 0.85), ease(t, 49.8, 50.6) * fade]
  const look = { dash: 2.4 * unit / siding.long, gap: 0.6, half: 0.26 * unit * size }
  for (const side of [-1, 1]) drawLine(siding, tone, look, brush, turn, size, side * 1.35 * unit)
}

const toneOf = new Map(kinds.map(({ path, tone }) => [path, tone]))
const drawLines = (t, brush, turn, size, fade = 1) => {
  const bent = t > folds[0][0] && t < folds[0][1]
  brush.trace(mark(t), bins, paths.length)
  for (const path of paths) {
    if (path === siding) drawDashes(t, brush, turn, size, fade)
    else drawLine(path, [...scale(toneOf.get(path), 0.62), fade], { trace: rowOf.get(path), bent }, brush, turn, size)
  }
}

export const drawSmall = (t, brush, turn, size, fade) => {
  drawLines(t, brush, turn, size, fade)
  drawStops(t, brush, turn, size, fade)
}

const moved = (id, from, to) => abs(along(id, to) - along(id, from)) < unit * 10

export const lightSmall = (from, to, brush, turn, gain, radius) => {
  for (let id = 0; id < count; id++) {
    if (!moved(id, from, to)) continue
    onLine(id, from, a)
    onLine(id, to, b)
    const p = turn(a), q = turn(b)
    brush.spark(p[0], p[1], p[2], q[0], q[1], q[2], lights[id].kind.tone, gain * arriving(id, from), radius)
  }
}

export const drawNetwork = (t, brush) => {
  if (t < 48.9 || t >= folds[0][1]) return
  const turn = bend(t)
  const [cx, cy] = world(...centre), zone = ease(t, 49.6, 51)
  if (t < folds[0][0]) brush.plate([cx, cy, -20], [52 * unit, 0, 0], [0, 40 * unit, 0], { corner: 14 * unit, fill: scale(night.zone, 0.8), fade: zone })
  mirrorTowers(t, brush)
  drawLines(t, brush, turn, 1)
  drawStops(t, brush, turn, 1, 1, 1 - 0.72 * ease(t, 70, 71.4) * (1 - ease(t, 75, 76.4)))
  drawTowers(t, brush)
}

const strands = 5

const sheen = Float64Array.from(lights, (_, id) => 0.1 + 0.5 * chance(id, 18) ** 3)
const drawThread = (id, t, [x, y, z], tone, gain, brush) => {
  for (let j = 1; j <= strands; j++) {
    threadAt(id, t, j, b)
    brush.spark(x, y, z, b[0], b[1], b[2], tone, gain * (1 - (j - 1) / strands), 9, (strands - j + 0.01) / (strands - j + 1))
    x = b[0]
    y = b[1]
    z = b[2]
  }
}

const absent = (id, t) => !seen(id, t) || resting(id, t) || t > 75.6 && lights[id].kind.name === 'Vega' || id === hero && t > 52 && t < arrives

const spirit = Float64Array.from(lights, (_, id) => 3 + 22 * chance(id, 19) ** 6)
const strength = (id, t, kind) => {
  if (riding(id, t)) return (kind.name === 'unknown' ? 6 : 1.1 + flash(id, t) * 8) * arriving(id, t)
  if (t > 52) return kind.fate && kind.two ? 0.75 : 2.6
  return seen(id, t) * spirit[id]
}
const reach = (id, t) => riding(id, t) ? 26 : t > 52 ? 34 : 13

const tint = [0, 0, 0]
const tinted = ({ tone, grain }, warm, grey) => {
  for (let i = 0; i < 3; i++) tint[i] = mix(mix(tone[i], lamp[i], warm), grain[i], grey)
  return tint
}

export const lightCrowd = (from, to, brush, camera) => {
  if (from >= folds[0][1]) return
  const turn = bend(from), later = bend(to), under = turned(from, camera.eye), behind = veil(from, brush)
  for (let id = 0; id < count; id++) {
    if (absent(id, from) || riding(id, from) && !moved(id, from, to)) continue
    const { kind } = lights[id], free = loose(id, from)
    whereIs(id, from, a)
    if (free) drawThread(id, from, a, kind.tone, sheen[id] * free * seen(id, from), brush)
    whereIs(id, to, b)
    if (covers(from, a[0], a[1]) || under && a[0] > hinge) continue
    const p = turn(a), q = later(b)
    brush.spark(p[0], p[1], p[2], q[0], q[1], q[2], tinted(kind, 0.2 * free, greyed(id, from)), strength(id, from, kind) * (1 - behind(a[0], a[1])), reach(id, from))
  }
}

const sparse = kinds.map(({ count, path }) => path.long / unit / count)

const shineThrough = (from, to, brush, glow) => {
  const turn = backwards(from), later = backwards(to)
  for (let id = 0; id < count; id++) {
    onLine(id, from, a)
    const inside = ramp((a[0] - hinge) / unit, 1.5, 6)
    if (!inside || !moved(id, from, to)) continue
    onLine(id, to, b)
    const { kind, k } = lights[id], p = turn(a), q = later(b), gain = glow * inside * sparse[k] * arriving(id, from)
    brush.spark(p[0], p[1], p[2], q[0], q[1], q[2], kind.tone, 0.05 * gain, 220)
    brush.spark(p[0], p[1], p[2], q[0], q[1], q[2], kind.tone, 0.008 * gain, 640)
  }
}

export const lightThrough = (from, to, brush, camera) => {
  const glow = facing(from, camera.eye) * (1 - ease(from, 82.5, 82.95))
  if (glow) brush.through(() => shineThrough(from, to, brush, glow))
}
