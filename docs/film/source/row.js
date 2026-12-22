import { faction } from './faction.js'
import { jobs, resultOf, water } from './ledger.js'
import { says } from './clock.js'
import { unit } from './map.js'
import { onPage } from './sheet.js'
import { added, empty } from './plan.js'
import { clamp, ease, hypot, max, min, mix, pow, pulse, ramp, smooth, sqrt, sum } from './math.js'

export const grain = 1.5 * unit
const side = 6
export const half = side * grain / 2
export const rise = grain / (side * side * faction.light)
export const thick = 36
const pitch = 16.5
const beat = 0.25
export const seats = Object.fromEntries(jobs.map(({ name }, i) => [name, 80 + (i - (jobs.length - 1) / 2) * pitch]))

const deals = i => 87.9 + i * beat
const dealt = (i, t) => 1 - pow(1 - ramp(t, deals(i), deals(i) + 0.3), 3)
const kept = (name, t) => 1 - ease(t, empty[name] + 0.04, empty[name] + 0.5)

export const high = water.worth * rise
const hangs = -resultOf(water.from) * rise + thick
export const dive = { from: 98.3, long: 0.5 }
export const lift = { from: 99.15, long: 0.6 }
const heave = x => smooth(pow(x, 0.72))
const plunge = x => x * x
const shut = x => x * x * x
const sunk = x => min(1, smooth(x) * (high + hangs) / high)

const earning = jobs.filter(({ result }) => result > 0).toReversed()
const losing = jobs.filter(({ result }) => result < 0)
const shuts = [[103.75, 0.33], [103.95, 0.45]]
const sinks = losing.map(({ name, result }, i) => ({ name, by: result, from: says('jobs', 3) + i * beat, long: 0.32, way: plunge }))
export const struck = (name, t) => sum(sinks.filter(sink => sink.name === name), ({ by, from, long }) => sqrt(by / sinks.at(-1).by) * pulse(t, from + long, 0.04, 0.6))
export const changes = [
  ...earning.map(({ name, result }, i) => ({ name, by: result, from: says('jobs', 2) + i * beat, long: 0.69, way: heave })),
  ...sinks,
  { name: water.to, by: -water.worth, ...dive, way: sunk },
  { name: water.from, by: water.worth, ...lift, way: smooth },
  ...faction.plan.close.map((name, i) => ({ name, by: -resultOf(name), from: shuts[i][0], long: shuts[i][1], way: shut })),
]
export const levelOf = (name, t) => sum(changes.filter(change => change.name === name), ({ by, from, long, way }) => by * way(ramp(t, from, from + long)))

export const footOf = z => z + thick * (clamp(z / 60 + 1) - 1)

export const slabAt = t => {
  const over = smooth(ramp(t, dive.from + 0.2, lift.from + 0.05)), rising = t >= lift.from
  const top = rising ? footOf(levelOf(water.from, t) * rise) : mix(high, -hangs, smooth(ramp(t, dive.from, dive.from + dive.long)))
  return { u: mix(seats[water.to], seats[water.from], over), top }
}

export const row = t => jobs.map((job, i) => {
  const out = dealt(i, t) * (empty[job.name] ? kept(job.name, t) : 1), z = levelOf(job.name, t) * rise, over = added(job.name, t) * rise
  return { ...job, u: seats[job.name], v: mix(30, half / unit, out), out, z, over, full: job.result * rise }
})

export const cardOf = ({ u, v, z, over, out }) => {
  const tall = thick / 2 * min(1, out * 3)
  return { at: onPage(u, v, footOf(z) + over + tall + 3), half: [half, half, tall] }
}

export const stirred = (from, to) => {
  const now = row(to), [a, b] = [from, to].map(slabAt)
  return max(hypot((b.u - a.u) * unit, b.top - a.top), ...row(from).map((job, i) => hypot((job.v - now[i].v) * unit, job.z - now[i].z)))
}
