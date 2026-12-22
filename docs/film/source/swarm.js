import { unit, world } from './map.js'
import { lights } from './crowd.js'
import { says } from './clock.js'
import { chance, cos, floor, hypot, max, min, PI, pow, range, sin, smooth } from './math.js'

const hubs = range(30).map(i => {
  const a = i * 2.399963, r = pow((i + 0.7) / 30, 0.62)
  const [x, y] = world(r * cos(a) * 150, r * sin(a) * 104)
  return [x, y, (chance(i, 4) ** 1.4 * 84 - 6) * unit]
})
const busy = hubs.map((_, i) => 0.35 + chance(i, 6) ** 3 * 3)
const shares = busy.reduce((all, x) => [...all, (all.at(-1) ?? 0) + x], [])
const pick = x => shares.findIndex(share => share >= x * shares.at(-1))
const draws = range(1024).map(i => pick((i + 0.5) / 1024))

const slows = [43.84, 46.2]
const settle = x => x * x * x * x * (x * x - 3 * x + 2.5)
const rest = 0.955
const clock = t => {
  const [from, to] = slows, long = to - from
  const still = t < from ? 0 : t < to ? settle((t - from) / long) * long : long / 2 + t - to
  return t - 30 - still * rest
}

const waves = {
  owners: says('faction', 0), unknown: says('faction', 1), away: says('faction', 1), cash: says('faction', 1),
  out: says('faction', 3), stock: says('faction', 4), ships: says('faction', 5), home: says('faction', 6), lost: says('faction', 7),
}
const waveOf = ({ name, two, way }) => waves[two ? way > 0 ? 'out' : 'home' : name]
export const born = lights.map(({ kind, order }, id) => {
  const early = chance(id, 30) < 0.02 ? 35.8 + chance(id, 31) * 1.6 : Infinity
  return min(early, waveOf(kind) - 0.12 + pow(chance(id, 32), 2.2) * 1.1)
})

const each = pick => Float64Array.from(lights, (_, id) => pick(id))
const pace = each(id => 2.3 + chance(id, 10) * 2.4)
const phase = each(id => 40 - clock(born[id]) / pace[id])
const lace = each(id => 0.025 + 0.11 * chance(id, 17) ** 4)
const arch = each(id => 0.16 + chance(id, 12) ** 2 * 0.3)
const sway = each(id => (chance(id, 13) - 0.5) * 0.34)
const [offX, offY, offZ] = [14, 15, 16].map(k => each(id => (chance(id, k) + chance(id, k + 40) - 1) * 9 * unit))

const visit = (id, leg) => hubs[draws[floor(chance(id, 100 + leg) * 1024)]]

const legs = new Int32Array(lights.length * 2)
const [fromX, fromY, fromZ, wayX, wayY, wayZ, sideX, sideY, high] = range(9).map(() => new Float64Array(legs.length))
const start = (id, leg, k) => {
  const a = visit(id, leg), b = visit(id, leg + 1)
  legs[k] = leg
  fromX[k] = a[0]
  fromY[k] = a[1]
  fromZ[k] = a[2]
  wayX[k] = b[0] - a[0]
  wayY[k] = b[1] - a[1]
  wayZ[k] = b[2] - a[2]
  sideX[k] = wayX[k] * sway[id]
  sideY[k] = wayY[k] * sway[id]
  high[k] = hypot(wayX[k], wayY[k]) * arch[id]
}

let asked, told
export const flying = (id, t, late, out) => {
  if (t !== asked) told = clock(asked = t)
  const now = max(40, (told - late * lace[id]) / pace[id] + phase[id]), leg = floor(now), k = id * 2 + leg % 2
  if (legs[k] !== leg) start(id, leg, k)
  const w = smooth(now - leg), up = sin(w * PI)
  out[0] = fromX[k] + wayX[k] * w - sideY[k] * up + offX[id]
  out[1] = fromY[k] + wayY[k] * w + sideX[k] * up + offY[id]
  out[2] = fromZ[k] + wayZ[k] * w + high[k] * up + offZ[id]
}
