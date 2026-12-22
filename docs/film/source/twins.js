import { twins } from './faction.js'
import { twin } from './ledger.js'
import { drawPanes, drawSquare } from './city.js'
import { lights, onLine } from './crowd.js'
import { routes } from './map.js'
import { inTown, shrink, small } from './town.js'
import { dark, lamp, night } from './tone.js'
import { said, says } from './clock.js'
import { painted } from './writing.js'
import { add, ease, max, min, range, scale } from './math.js'

const each = 9.6
const deep = 50
const face = -96
const high = 24
const rowAt = [-78, -152]
const tunnel = 34
const starts = -twin[0].cameIn * each / 2
const slide = [says('twins', 5) - 0.1, said('twins', 5) + 0.03]
export const apart = t => 800 * (1 - ease(t, ...slide))
const here = t => ease(t, 97.3, 98.4) * (1 - ease(t, 107.8, 108.6))
const shows = t => ease(t, 98.9, 100.4) * (1 - ease(t, 105.9, 106.9))

const block = (from, to, row) => ({ at: [starts + (from + to) / 2 * each, face, rowAt[row]], half: [(to - from) / 2 * each - 1.2, deep / 2, high] })

const parts = twin.flatMap(({ cost, cameIn, used, made }, side) => {
  const wins = made > 0
  const goods = twins.sold * cost
  return [
    { ...block(0, wins ? used : cameIn, 0), tone: scale(night.ink, 0.8) },
    wins && { ...block(used, cameIn, 0), tone: scale(night.ink, 0.8), says: lamp },
    ...range(twins.sold).map(k => ({ ...block(k * cost, (k + 1) * cost, 1), tone: night.goods, price: cost })),
    used > goods && goods < cameIn && { ...block(goods, min(cameIn, used), 1), tone: night.soft },
    !wins && { ...block(max(cameIn, goods), used, 1), tone: night.short, says: night.short },
  ].filter(Boolean).map(part => ({ ...part, side }))
})

const at = ([x, y, z], side, t) => inTown(x + side * apart(t), y, z)
export const bricks = t => shows(t) ? parts.map(part => ({ at: at(part.at, part.side, t), half: part.half })) : []

const speaks = [says('twins', 3), says('twins', 4)]

const drawParts = (t, brush, seen) => parts.forEach(part => {
  const lit = part.says ? ease(t, speaks[part.side] - 0.08, speaks[part.side] + 0.3) : 0
  const glow = add(scale(part.says ?? lamp, 1.6 * lit * seen), scale(dark, 1 - seen))
  brush.solid(at(part.at, part.side, t), part.half, { corner: 5, bevel: 2.4, axis: 1, tone: scale(part.tone, seen * 0.8), glow })
})

const drawPrices = (t, brush, seen) => parts.forEach(({ at: [x, y, z], side, price }) => {
  if (price) brush.write(`${price}`, at([x, y - deep / 2 - 0.4, z - 13], side, t), { size: 37, right: [1, 0, 0], up: [0, 0, 1], fade: seen, ...painted })
})

const drawTunnel = (t, brush, seen) => twin.forEach((_, side) => rowAt.forEach((z, row) => {
  const from = at([box.from[0], face, z], side, t), to = at([box.to[0], face, z], side, t), way = [1, 0, 0]
  brush.tube(from, to, way, way, tunnel, scale(row ? night.goods : night.ink, 0.5 * seen), {})
}))

const drawNumbers = (t, brush) => twin.forEach(({ made }, side) => {
  const wins = made > 0, x = starts + (wins ? twin[side].cameIn : twin[side].used) * each
  brush.write(wins ? `+${made}` : `\u2212${-made}`, at([x, face - deep / 2, -322], side, t), {
    size: 150, right: [1, 0, 0], up: [0, 0, 1], align: 1, face: 'heavy', even: true, tone: scale(wins ? lamp : night.short, 1.1),
    fade: ease(t, speaks[side], speaks[side] + 0.35) * (1 - ease(t, 105.9, 106.6)),
  })
})

const box = { from: [-336, -130], to: [384, 345] }
const hides = 360
const path = routes.Exchange
const inside = s => {
  const { x, y } = path.at(s), [a, b] = shrink([x, y, 0]), [ox, oy] = inTown(0, 0)
  return a - ox > box.from[0] && a - ox < box.to[0] && b - oy > box.from[1] && b - oy < box.to[1]
}
const cuts = path.cuts(0, path.long, 200).filter(inside)

const drawEarth = (t, brush, x, half) => {
  const seen = shows(t), side = [1, 0, 0], y = face + tunnel
  if (seen) brush.ribbon(inTown(x, y, -5), inTown(x, y, -330), side, side, [...night.zone, seen], [...scale(night.zone, 0.5), 0], { half })
}

const drawStreet = (t, brush, x, fade) => {
  const middle = [0, 1].map(i => (box.from[i] + box.to[i]) / 2), reach = [0, 1].map(i => (box.to[i] - box.from[i]) / 2)
  brush.plate(inTown(middle[0] + x, middle[1], 0.5), [reach[0], 0, 0], [0, reach[1], 0], { fill: scale(night.zone, 0.42), fade })
  drawEarth(t, brush, middle[0] + x, reach[0])
  brush.plate(inTown(middle[0] + x, box.from[1], -2), [reach[0], 0, 0], [0, 0, 1.6], { fill: scale(night.ink, 0.5), fade })
  for (let i = 1; i < cuts.length; i++) {
    const [p, q] = [path.at(cuts[i - 1] + 1e-4), path.at(cuts[i] - 1e-4)]
    const [from, to] = [p, q].map(({ x: a, y: b }) => shrink([a, b, 6]))
    const tone = [...scale(night.trade, 0.8), fade]
    brush.ribbon([from[0] + x, from[1], 1], [to[0] + x, to[1], 1], [-p.dy, p.dx, 0], [-q.dy, q.dx, 0], tone, tone, { half: 150 * small })
  }
}

export const drawTwins = (t, brush) => {
  const other = ease(t, 97.8, 98.6), over = t < slide[1]
  drawStreet(t, brush, 0, here(t))
  if (over) {
    drawStreet(t, brush, apart(t), other)
    if (other) {
      drawSquare(t, brush, apart(t))
      drawPanes(t, brush, apart(t))
    }
  }
  const seen = shows(t)
  if (!seen) return
  drawParts(t, brush, seen)
  drawPrices(t, brush, seen)
  drawTunnel(t, brush, seen)
  drawNumbers(t, brush)
}

const a = [0, 0, 0], b = [0, 0, 0]
export const lightTwins = (from, to, brush) => {
  const near = here(from), sides = [[0, 1], [apart(from), 1 - ease(from, slide[1] - 0.4, slide[1])]].filter(([, gain]) => gain)
  const [ox, oy] = inTown(0, 0)
  lights.forEach(({ kind }, id) => {
    if (kind.name !== 'Exchange') return
    onLine(id, from, a)
    onLine(id, to, b)
    const p = shrink(a), q = shrink(b)
    if ([p, q].some(([x, y]) => x - ox < box.from[0] || x - ox > hides || y - oy < box.from[1] || y - oy > box.to[1])) return
    for (const [x, gain] of sides) brush.spark(p[0] + x, p[1], p[2], q[0] + x, q[1], q[2], kind.tone, 0.8 * near * gain, 3)
  })
}
