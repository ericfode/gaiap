import { inTown } from './town.js'
import { night } from './tone.js'
import { chance, cos, ease, floor, mix, PI, range, scale, sin, span, sub, unit } from './math.js'

const lane = (x, y, z, turn, long = 2600) => {
  const a = turn * PI / 180
  return [[x - sin(a) * long, y - cos(a) * long, z], [x + sin(a) * long, y + cos(a) * long, z]]
}

const named = [
  { name: 'Cash', tone: night.ink, r: 26, line: lane(-150, 1500, -345, 0), sign: [-240, 420, -290], shown: [96.45, 97.75] },
  { name: 'Debts', tone: night.fund, r: 26, line: lane(260, 560, -420, 45), sign: [205, 420, -322], shown: [96.65, 97.75] },
  { name: 'Costs', tone: night.goods, r: 26, line: lane(0, 720, -150, 90), sign: [-330, 660, -110], shown: [97.7, 99.0] },
  { name: 'Contracts', tone: night.trade, r: 22, dash: 60, line: lane(420, 760, -270, -45), sign: [200, 700, -220], shown: [97.9, 99.0] },
]

const headings = [0, 45, 90, 135]
const others = range(46).map(i => ({
  tone: [night.ink, night.fund, night.goods, night.trade][floor(chance(i, 85) * 4)], r: 5 + chance(i, 82) ** 3 * 16, dim: 0.5,
  line: lane((chance(i, 83) - 0.5) * 2600, (chance(i, 84) - 0.1) * 2600, -560 - chance(i, 81) * 800, headings[floor(chance(i, 80) * 4)], 3000),
}))
const tubes = [...named, ...others]
const pieces = 24

const seen = (t, camera) => camera.eye[2] < 0 ? 1 - ease(t, 98.9, 99.85) : 0

const drawNames = (t, brush, camera) => named.forEach(({ name, tone, sign, shown }) =>
  brush.label(camera, name, inTown(...sign), { size: 64, face: 'heavy', tone: scale(tone, 1.3), fade: span(t, ...shown, 0.25, 0.25) }))

export const drawTunnels = (t, brush, camera) => {
  const fade = seen(t, camera)
  if (!fade) return
  for (const { line: [a, b], r, tone, dash = 0, dim = 1 } of tubes) {
    const way = unit(sub(b, a)), long = 5200
    const at = k => inTown(...a.map((x, i) => mix(x, b[i], k / pieces)))
    range(pieces).forEach(k => brush.tube(at(k), at(k + 1), way, way, r, scale(tone, 1.4 * dim * fade), { start: k / pieces * long, end: (k + 1) / pieces * long, dash, gap: 0.6 }))
  }
  drawNames(t, brush, camera)
}

export const lightTunnels = (from, to, brush, camera) => {
  const fade = seen(from, camera)
  if (!fade) return
  tubes.forEach(({ line: [a, b], r, tone, dash }, j) => {
    if (dash) return
    const n = r > 20 ? 90 : 26
    for (let i = 0; i < n; i++) {
      const go = t => ((i + chance(i, 90 + j) * 0.7) / n + t * (0.05 + 0.03 * chance(j, 91))) % 1
      const k = go(from), l = go(to)
      if (l < k) continue
      const off = [0, 1, 2].map(c => (chance(i * 3 + c, 92 + j) - 0.5) * r * 0.8)
      const p = inTown(...a.map((x, c) => mix(x, b[c], k) + off[c])), q = inTown(...a.map((x, c) => mix(x, b[c], l) + off[c]))
      brush.spark(...p, ...q, tone, 9 * fade, 3.6)
    }
  })
}
