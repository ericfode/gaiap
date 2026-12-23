import { along, lights, onLine } from './crowd.js'
import { born, flying } from './swarm.js'
import { bases, cell, flight, hop, lands, parts, pillars, pillarSlot, returns, top } from './towers.js'
import { says } from './clock.js'
import { unit } from './map.js'
import { chance, ease, exp, floor, max, mix, PI, pow, ramp, range, sin, smooth } from './math.js'

const snap = says('rule', 1)
const fall = 0.42
const outward = ({ kind }, id) => max(...[0.1, 0.6].map(late => {
  const s = along(id, snap + late) / kind.path.long
  return kind.name === 'owners' ? 1 - s : s
}))
const drops = lights.map((light, id) => snap + 0.02 + (light.kind.loop ? 0.1 * chance(id, 25) : 0.08 + 0.52 * outward(light, id)) + chance(id, 20) * 0.07)
const inTower = lights.map((light, id) => lands(light) + (chance(id, 21) - 0.5) * 0.05)
const splits = lights.map(light => light.kind.fate ? parts(light) : Infinity)
const homes = lights.map((light, id) => returns(light) + chance(id, 22) * 0.1)
const trip = 0.95

const p = [0, 0, 0], q = [0, 0, 0]
const bridge = (out, a, b, across, up, arch) => {
  out[0] = mix(a[0], b[0], across)
  out[1] = mix(a[1], b[1], across)
  out[2] = mix(a[2], b[2], up) + arch
}

const seat = (id, late, out) => {
  const light = lights[id]
  late && light.kind.fate ? cell(pillars[light.kind.fate], pillarSlot(light), out) : cell(bases[light.side], light.slot, out)
}

const fine = 4096
const sampled = curve => {
  const marks = Float64Array.from(range(fine + 2), i => curve(i / fine))
  return x => {
    const at = x * fine, i = floor(at)
    return mix(marks[i], marks[i + 1], at - i)
  }
}
const glide = sampled(x => smooth(pow(x, 1.1))), plunge = sampled(x => pow(x, 2.6))
const falling = (id, t, out, late = 0) => {
  flying(id, t, late, p)
  onLine(id, t, q, late * 0.8 * unit)
  const x = ramp(t - late * 0.014, drops[id] - fall, drops[id])
  bridge(out, p, q, glide(x), plunge(x), 0)
}

const pouring = (id, t, out) => {
  onLine(id, t, p)
  seat(id, false, q)
  const x = ramp(t, inTower[id] - flight, inTower[id])
  const over = (top * 0.35 + chance(id, 23) * 30 * unit) * sin(PI * pow(x, 0.8))
  bridge(out, p, q, smooth(x), smooth(pow(x, 0.7)), over)
}

const parting = (id, t, out) => {
  seat(id, false, p)
  seat(id, true, q)
  const x = ramp(t, splits[id], splits[id] + hop)
  bridge(out, p, q, smooth(pow(x, 0.8)), pow(x, 2), 9 * unit * sin(PI * x) * chance(id, 24))
}

const leaving = (id, t, out) => {
  seat(id, true, p)
  onLine(id, t, q)
  const x = ramp(t, homes[id], homes[id] + trip)
  bridge(out, p, q, smooth(x), smooth(pow(x, 0.9)), 16 * unit * sin(PI * x))
}

export const threadAt = (id, t, late, out) => t < drops[id] - fall ? flying(id, t, late, out) : falling(id, t, out, late)

export const whereIs = (id, t, out) => {
  if (t < drops[id]) threadAt(id, t, 0, out)
  else if (t < inTower[id] - flight) onLine(id, t, out)
  else if (t < inTower[id]) pouring(id, t, out)
  else if (t < splits[id]) seat(id, false, out)
  else if (t < splits[id] + hop) parting(id, t, out)
  else if (t < homes[id]) seat(id, true, out)
  else if (t < homes[id] + trip) leaving(id, t, out)
  else onLine(id, t, out)
}

export const loose = (id, t) => t < drops[id] ? 1 : 1 - ramp(t, drops[id], drops[id] + 0.12)
export const riding = (id, t) => t >= drops[id] && t < inTower[id] - flight || t >= homes[id] + trip
export const resting = (id, t) => t >= inTower[id] && t < splits[id] || t >= splits[id] + hop && t < homes[id]
export const flash = (id, t) => t >= drops[id] && t < drops[id] + 1.4 ? exp(-(t - drops[id]) * 4) : 0
export const seen = (id, t) => ease(t, born[id], born[id] + 0.35)
export const greyed = (id, t) => t < homes[id] ? ramp(t, inTower[id] - flight, inTower[id]) : 1 - ramp(t, homes[id], homes[id] + trip)
