import { acos, atan2, ceil, cos, hypot, max, min, sign, sin, tan } from './math.js'

const heading = (a, b) => {
  const x = b[0] - a[0], y = b[1] - a[1], long = hypot(x, y)
  return { x: x / long, y: y / long, long }
}

const bend = (before, p, after, r) => {
  const a = heading(before, p), b = heading(p, after)
  const side = sign(a.x * b.y - a.y * b.x)
  const turn = acos(max(-1, min(1, a.x * b.x + a.y * b.y)))
  if (turn < 1e-4) return null
  const reach = min(r * tan(turn / 2), a.long * 0.5, b.long * 0.5), radius = reach / tan(turn / 2)
  const from = [p[0] - a.x * reach, p[1] - a.y * reach]
  const middle = [from[0] - a.y * side * radius, from[1] + a.x * side * radius]
  return { from, to: [p[0] + b.x * reach, p[1] + b.y * reach], middle, radius, side, turn, start: atan2(from[1] - middle[1], from[0] - middle[0]) }
}

const straight = (a, b) => {
  const way = heading(a, b)
  return { long: way.long, at: s => ({ x: a[0] + way.x * s, y: a[1] + way.y * s, dx: way.x, dy: way.y }) }
}

const curve = ({ middle, radius, side, turn, start }) => ({
  long: radius * turn,
  round: true,
  at(s) {
    const a = start + side * s / radius
    return { x: middle[0] + cos(a) * radius, y: middle[1] + sin(a) * radius, dx: -sin(a) * side, dy: cos(a) * side }
  },
})

export const track = (points, r = 6) => {
  const legs = []
  let last = points[0]
  for (let i = 1; i < points.length - 1; i++) {
    const corner = bend(points[i - 1], points[i], points[i + 1], r)
    if (!corner) continue
    legs.push(straight(last, corner.from), curve(corner))
    last = corner.to
  }
  legs.push(straight(last, points.at(-1)))
  let long = 0
  for (const leg of legs) {
    leg.start = long
    long += leg.long
  }
  const at = s => {
    let i = legs.length - 1
    while (i > 0 && legs[i].start > s) i--
    return legs[i].at(s - legs[i].start)
  }
  const cuts = (from, to, step) => {
    const marks = new Set([from, to])
    for (const { start, long, round } of legs) {
      const pieces = round ? 10 : max(1, ceil(long / step))
      for (let k = 0; k <= pieces; k++) marks.add(start + long * k / pieces)
    }
    return [...marks].filter(s => s >= from && s <= to).sort((a, b) => a - b).filter((s, i, all) => !i || s - all[i - 1] > 1e-6)
  }
  return { long, at, cuts, points }
}
