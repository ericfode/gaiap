import { jobs } from './ledger.js'
import { footOf, row, thick } from './row.js'
import { flights, landings } from './plan.js'
import { onPage } from './sheet.js'
import { night } from './tone.js'
import { ceil, chance, floor, max, mix, PI, pow, ramp, range, sin, smooth } from './math.js'

const across = 10, gap = 84
const deck = ({ u, v, z, over = 0 }) => onPage(u, v, z < -30 ? footOf(z) - 20 : footOf(z) + over + thick + 8)
const lines = Object.fromEntries(jobs.map(({ name, ships }) => [name, ceil((ships + (landings[name]?.length ?? 0)) / across)]))
const sits = (job, i) => {
  const [x, y, z] = deck(job)
  return [x + (i % across - (across - 1) / 2) * gap, y + (floor(i / across) - (lines[job.name] - 1) / 2) * gap, z]
}

const gone = (name, i, t) => flights.some(ship => ship.from === name && ship.berth === i && t >= ship.leaves)
const here = (job, t) => [
  ...range(job.ships).filter(i => !gone(job.name, i, t)),
  ...flights.filter(ship => ship.to === job.name && t >= ship.at).map(({ seat }) => seat),
]

const find = (list, name) => list.find(job => job.name === name)
const flying = (ship, i, list, t) => {
  const x = ramp(t, ship.leaves, ship.at), w = smooth(pow(x, 0.9)), arch = sin(PI * pow(x, 0.85))
  const p = sits(find(list, ship.from), ship.berth), q = sits(find(list, ship.to), ship.seat)
  return [mix(p[0], q[0], w), mix(p[1], q[1], w) + (chance(i, 60) - 0.2) * 1500 * arch, mix(p[2], q[2], smooth(x)) + (1300 + chance(i, 61) * 1500) * arch]
}

export const drawShips = (t, brush) => {
  for (const job of row(t)) if (job.out) for (const i of here(job, t)) {
    brush.plate(sits(job, i), [17, 0, 0], [0, 17, 0], { corner: 1e6, fill: night.ink, fade: job.out })
  }
}

const strands = 18
const drawTrail = (ship, i, t, brush) => {
  let a = flying(ship, i, row(t), t)
  for (let j = 1; j <= strands; j++) {
    const then = max(ship.leaves, t - j * 0.018), b = flying(ship, i, row(then), then)
    brush.spark(...a, ...b, night.ink, 0.55 * (1 - (j - 1) / strands), 9, (strands - j + 0.01) / (strands - j + 1))
    a = b
  }
}

export const lightShips = (a, b, brush) => {
  const now = row(a), later = row(b)
  now.forEach((job, k) => {
    if (job.out) for (const i of here(job, a)) brush.spark(...sits(job, i), ...sits(later[k], i), night.ink, 0.6 * job.out, 24)
  })
  flights.forEach((ship, i) => {
    if (a < ship.leaves || a >= ship.at) return
    drawTrail(ship, i, a, brush)
    brush.spark(...flying(ship, i, now, a), ...flying(ship, i, later, b), night.ink, 9, 32)
  })
}
