import { track } from './track.js'
import { floor, hypot, range } from './math.js'

export const unit = 100
const home = [-122, -16]
export const world = (x, y) => [(x - home[0]) * unit, (y - home[1]) * unit]
const line = (points, r = 7) => track(points.map(([x, y]) => world(x, y)), r * unit)

const octagon = (cx, cy, w, h, cut) => [
  [cx, cy + h], [cx + w - cut, cy + h], [cx + w, cy + h - cut], [cx + w, cy - h + cut], [cx + w - cut, cy - h],
  [cx - w + cut, cy - h], [cx - w, cy - h + cut], [cx - w, cy + h - cut], [cx - w + cut, cy + h], [cx, cy + h],
]
export const centre = [-4, 4]

export const loops = {
  cash: line(octagon(...centre, 40, 28, 13), 8),
  stock: line(octagon(...centre, 32, 20, 10), 6),
  ships: line(octagon(...centre, 24, 12, 7), 5),
}

export const owners = line([[-142, 66], [-79, 66], [-37.5, 24.5]])

export const routes = {
  Exchange: line([[8, 32], [8, 54], [34, 80], [104, 80]]),
  Guests: line([[-44, 4], [-84, 4], [-104, -16], [-142, -16]]),
  Freight: line([[36, 10], [74, 10], [104, 40], [142, 40]]),
  Salvage: line([[-16, 32], [-16, 62], [-38, 84], [-104, 84]]),
  Vega: line([[-10, -24], [-10, -52], [22, -84], [116, -84]]),
  'Outer run': line([[36, -2], [84, -2], [106, -24], [142, -24]]),
  'Deep ice': line([[-37.5, -17.5], [-70, -50], [-142, -50]]),
}

export const lost = line([[29.5, -17.5], [68, -56], [142, -56]])
export const away = line([[29.5, 25.5], [58, 54], [142, 54]])
export const siding = line([[-26, -24], [-26, -58], [-44, -76], [-84, -76]])

export const half = 1.7 * unit

export const stops = [
  ...Object.entries(routes).flatMap(([name, path]) => [{ path, s: 0, r: 3 }, { path, s: path.long, r: 3.4, name }]),
  { path: owners, s: 0, r: 3.4, name: 'Owners' }, { path: owners, s: owners.long, r: 3 },
  { path: lost, s: 0, r: 3 }, { path: lost, s: lost.long, r: 3.4, name: 'Lost' },
  { path: away, s: 0, r: 3 },
  { path: siding, s: 0, r: 3 },
].map(({ path, s, ...stop }) => {
  const { x, y } = path.at(s)
  return { x, y, ...stop }
})

const nearest = (path, { x, y }) => range(floor(path.long / 20)).map(i => i * 20).reduce((best, s) => {
  const p = path.at(s), d = hypot(p.x - x, p.y - y)
  return d < best.d ? { s, d } : best
}, { d: Infinity }).s

export const callsOnCash = stops.filter(({ r }) => r === 3).map(stop => nearest(loops.cash, stop))

const between = { Guests: [52], Exchange: [40, 92], Freight: [46, 96], Salvage: [46, 84], Vega: [52, 96], 'Outer run': [62, 96], 'Deep ice': [58, 92] }
export const halts = Object.entries(between).flatMap(([name, list]) => list.map(s => routes[name].at(s * unit)))

