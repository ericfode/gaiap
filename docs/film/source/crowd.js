import { faction } from './faction.js'
import { totals } from './ledger.js'
import { lamp, night } from './tone.js'
import { away, callsOnCash, loops, lost, owners, routes, siding, unit } from './map.js'
import { abs, ceil, clamp, ease, floor, max, min, range, round, sum } from './math.js'

const better = ({ spent, returned }) => returned > spent
const home = ({ name, returned }) => ({ side: 0, name, amount: returned, path: routes[name], way: -1, two: true, tone: night.trade, grain: night.trade })
const out = route => ({ side: 1, name: route.name, amount: route.spent, path: routes[route.name], way: 1, two: true, tone: night.trade, grain: night.soft, fate: better(route) ? 'more' : 'less' })
const kept = (name, tone) => ({ side: 1, name, amount: faction.kept[name], path: loops[name], way: 1, loop: true, tone, grain: tone })
const left = (name, path, tone, fate) => ({ side: 1, name, amount: faction[name], path, way: 1, tone, grain: tone, fate })

export const kinds = [
  { side: 0, name: 'owners', amount: faction.owners, path: owners, way: 1, tone: night.fund, grain: night.fund },
  ...faction.routes.map(home),
  kept('cash', night.ink), kept('stock', night.goods), kept('ships', night.build), left('away', away, night.trade),
  ...faction.routes.filter(better).map(out),
  ...faction.routes.filter(route => !better(route)).map(out),
  left('lost', lost, night.short, 'lost'), left('unknown', siding, lamp, 'unknown'),
]

export const each = round(totals.cameIn / faction.light)

const share = (items, count) => {
  const whole = sum(items, item => item.amount)
  const exact = items.map(item => item.amount / whole * count)
  const counts = exact.map(floor)
  const order = range(items.length).sort((a, b) => exact[b] - counts[b] - exact[a] + counts[a])
  order.slice(0, count - sum(counts)).forEach(i => counts[i]++)
  return counts
}

for (const side of [0, 1]) {
  const mine = kinds.filter(kind => kind.side === side)
  let first = 0
  share(mine, each).forEach((count, i) => {
    Object.assign(mine[i], { count, first })
    first += count
  })
}

export const lights = kinds.flatMap((kind, k) => range(kind.count).map(i => ({ kind, k, order: i, side: kind.side, slot: kind.first + i })))
export const count = lights.length

const speed = 8 * unit
const spacing = 17 * unit

const seat = (i, n, long, rows) => {
  const trains = max(2, round(long / spacing)), each = ceil(n / trains), inside = i % each
  const column = (floor(inside / rows) + 0.5) / ceil(each / rows)
  return [(floor(i / each) + 0.12 + column * 0.7) / trains * long, inside % rows - (rows - 1) / 2]
}

lights.forEach(light => {
  const { path, count: n, two, way } = light.kind
  const [start, row] = seat(light.order, n, path.long, two ? 3 : 4)
  light.start = start
  light.across = (two ? way * 0.8 + row * 0.44 : row * 0.72) * unit
})

export const parked = id => {
  const { kind, order } = lights[id]
  return kind.path.long - (3 + order * 3.1) * unit
}

export const along = (id, t, late = 0) => {
  const { kind, start } = lights[id]
  if (kind.name === 'unknown') return parked(id)
  const long = kind.path.long, run = start + speed * (t - 49), s = max(0, (run < long ? run : run - floor(run / long) * long) - late)
  return kind.way > 0 ? s : long - s
}

export const onLine = (id, t, out, late = 0) => {
  const { kind, across } = lights[id]
  const { x, y, dx, dy } = kind.path.pass(along(id, t, late))
  const side = kind.name === 'unknown' ? 0 : across
  out[0] = x - dy * side
  out[1] = y + dx * side
  out[2] = 0.35 * unit
}

export const trails = k => 1 - ease(k, 0.45, 0.97)

const hidden = 2.6 * unit
const clears = away => clamp((away - hidden) / (1.6 * unit))
export const arriving = (id, t) => {
  const { kind } = lights[id], long = kind.path.long
  if (kind.name === 'unknown' || kind.loop && kind.name !== 'cash') return 1
  const s = along(id, t)
  if (kind.name === 'away') return clears(s) * trails(s / long)
  if (!kind.loop) return min(clears(s), clears(long - s))
  return callsOnCash.some(call => min(abs(s - call), long - abs(s - call)) < hidden) ? 0 : 1
}
