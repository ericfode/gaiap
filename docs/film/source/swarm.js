import { unit, world } from './map.js'
import { lights } from './crowd.js'
import { says } from './clock.js'
import { chance, cos, floor, hypot, max, min, mix, PI, pow, range, sin, smooth } from './math.js'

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

const habits = lights.map((_, id) => {
  const pace = 2.3 + chance(id, 10) * 2.4
  return {
    pace, phase: 40 - clock(born[id]) / pace, lace: 0.025 + 0.11 * chance(id, 17) ** 4,
    arch: 0.16 + chance(id, 12) ** 2 * 0.3, sway: (chance(id, 13) - 0.5) * 0.34,
    off: [14, 15, 16].map(k => (chance(id, k) + chance(id, k + 40) - 1) * 9 * unit),
  }
})

const visit = (id, leg) => hubs[draws[floor(chance(id, 100 + leg) * 1024)]]

export const flying = (id, t, late, out) => {
  const { pace, phase, lace, arch, sway, off } = habits[id]
  const now = max(40, (clock(t) - late * lace) / pace + phase), leg = floor(now), w = smooth(now - leg), up = sin(w * PI)
  const a = visit(id, leg), b = visit(id, leg + 1)
  const dx = b[0] - a[0], dy = b[1] - a[1]
  out[0] = a[0] + dx * w - dy * sway * up + off[0]
  out[1] = a[1] + dy * w + dx * sway * up + off[1]
  out[2] = mix(a[2], b[2], w) + hypot(dx, dy) * arch * up + off[2]
}
