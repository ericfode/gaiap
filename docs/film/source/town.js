import { away, loops, lost, owners, routes, siding, unit, world } from './map.js'
import { inset, onPage } from './sheet.js'
import { abs, ceil, chance, exp, floor, hypot, min, range } from './math.js'

const [wx, wy] = world(0, 0)
const [px, py] = onPage(inset.u + inset.wide / 2, inset.v + inset.tall / 2)
export const small = inset.wide / 320
export const yard = { at: [px, py], half: [inset.wide / 2 * unit, inset.tall / 2 * unit] }
export const shrink = ([x, y, z]) => [px + (x - wx) * small, py + (y - wy) * small, z * small]

const corner = shrink([...world(8, 54), 0])
export const inTown = (x, y, z = 0) => [corner[0] + x, corner[1] + y, z]

const lines = [...Object.values(loops), ...Object.values(routes), owners, lost, away, siding]
const spots = lines.flatMap(path => range(ceil(path.long / 120)).map(i => {
  const { x, y } = path.at(i * 120)
  const [a, b] = shrink([x, y, 0])
  return [a - corner[0], b - corner[1]]
}))
const clearing = (x, y) => spots.reduce((least, [a, b]) => min(least, abs(a - x) + abs(b - y) < 400 ? hypot(a - x, b - y) : 1e9), 1e9)

const west = onPage(inset.u, 0)[0] - corner[0], south = onPage(0, inset.v)[1] - corner[1]
const pitch = 84
const across = floor(inset.wide * unit / pitch), down = floor(inset.tall * unit / pitch)

const square = (x, y) => y > -470 && y < 340 && abs(x) < min(110 + (y + 470) * 0.78, 520) || abs(x) < 80 && y > -1500 && y < 0
const plain = range(across * down).flatMap(i => {
  const x = west + (i % across + 0.5) * pitch, y = south + (floor(i / across) + 0.5) * pitch
  const half = [24 + chance(i, 50) * 13, 24 + chance(i, 51) * 13]
  if (square(x, y) || clearing(x, y) < 30 + hypot(...half) * 0.9) return []
  const centre = exp(-hypot(x, y + 700) / 900)
  return [{ at: [x, y], half, high: 26 + chance(i, 52) ** 2 * (70 + 190 * centre) + 50 * centre, seed: i }]
})

const row = (x, y, w, d, high, seed) => ({ at: [x, y], half: [w / 2, d / 2], high, seed: seed + 5000 })
export const landmarks = {
  exchange: { ...row(0, 200, 208, 80, 196, 9), columns: 16, rows: 14 },
  roster: { ...row(-262, 190, 116, 84, 292, 10), columns: 12, rows: 26 },
  arena: { ...row(290, 132, 160, 76, 104, 11), columns: 4, rows: 1 },
}
export const around = [row(208, 312, 80, 60, 230, 16), row(104, 318, 70, 50, 250, 17), row(-140, 318, 86, 50, 170, 18), row(316, 300, 90, 60, 84, 19)]
export const others = [...plain, row(-420, 250, 90, 90, 120, 12), row(440, 262, 90, 80, 118, 13), row(-440, 110, 70, 80, 80, 14)]
