import { faction } from './faction.js'
import { cardOf, dive, grain, half, high, leaving, levelOf, lift, rise, row, seats, struck, unknown } from './row.js'
import { thickEnough } from './rising.js'
import { landings, layers } from './plan.js'
import { drawGlass } from './glass.js'
import { slab } from './water.js'
import { onPage, white } from './sheet.js'
import { unit } from './map.js'
import { night } from './tone.js'
import { blend, clamp, ease, max, min, mix, pulse, scale } from './math.js'

const { water, plan } = faction
const every = [...faction.jobs.map(({ name }) => name), unknown]
const outside = ['Outer run', unknown]
const looks = [
  [95.1, 95.8, [water.from], outside], [96.3, 96.9, [water.from, water.to], outside],
  [101.05, 101.75, every], [102.95, 103.2, plan.close], [104.7, 105.1, plan.room.map(({ name }) => name)],
]
const lit = (name, near, away = []) => near.includes(name) ? 1 : away.includes(name) ? 0.03 : 0.22
export const seen = (name, t) => looks.reduce((was, [from, to, ...names]) => mix(was, lit(name, ...names), ease(t, from, to)), 1)

const slabParts = (cash, t) => {
  if (!cash) return []
  const { u, low, top } = cash, ahead = t < dive.from ? 0 : 0.3, fresh = max(0, top) * (1 - ease(t, 99.8, 100.2)), spent = ease(t, 99.75, 100.0)
  const look = { u, name: water.from, tone: night.ink, glow: 0.4, ahead }, foot = high - top
  return [
    { ...look, low: fresh, high: top, foot: foot + fresh, tone: night.trade, glow: 0.14 },
    { ...look, low: 0, high: fresh, foot },
    { ...look, low, high: min(0, top), foot: 0, tone: scale(night.ink, 1 - spent) },
  ].filter(({ low, high }) => high > low && (low >= 0 || spent < 1))
}

const warned = t => 0.4 * ease(t, 103.0, 103.25) + 0.4 * pulse(t, 103.25, 0.2, 0.6)
const heat = (name, t) => 0.4 + 0.6 * struck(name, t) + (plan.close.includes(name) ? warned(t) : 0)
const jobParts = ({ name, u, z, full, shields }, cash, t) => {
  if (z < -1) return [{ name, u, low: z, high: 0, foot: 0, tone: shields ? night.soft : night.short, glow: shields ? 0.2 : heat(name, t) }]
  if (z < 1 || cash && name === water.from) return []
  const low = name === water.to && cash && t < lift.from ? clamp(cash.top, 0, z) : 0
  return [{ name, u, low, high: z, foot: full - z + low, tone: night.trade, glow: 0.14 }]
}

export const parts = t => {
  const cash = slab(t)
  return [...row(t).flatMap(job => jobParts(job, cash, t)), ...slabParts(cash, t)]
}
const partsAt = t => parts(t).filter(({ low, high }) => high - low > 2)
const boxOf = ({ u, low, high, ahead = 0 }) => {
  const from = low < 0 ? low : low + 3, to = high > 0 ? high : high - 3
  return { at: onPage(u, half / unit - ahead, (from + to) / 2), half: [half, half, (to - from) / 2] }
}

const shown = t => t > 87.9 && t < 108.5
export const stands = t => shown(t) ? [...partsAt(t).map(boxOf), ...row(t).map(cardOf)].filter(thickEnough) : []

const drawPart = (part, t, brush) => {
  const { at, half } = boxOf(part), { name, tone, glow, foot } = part
  brush.grains(at, half, { grain, first: [0, 0, foot / grain], tone: scale(tone, seen(name, t)), glow })
}

const deep = 900
const spillOf = ({ name, u, low, high, tone, glow }, t) => {
  const hangs = high <= 0, gain = hangs ? 1.3 * glow * min(1, -low / 500) : 0.2 * min(1, high / 500)
  return { at: hangs ? onPage(u, half / unit, -deep) : onPage(u, 2 * half / unit + 1, deep), tone: scale(tone, gain * seen(name, t) * deep * deep) }
}
const spilling = ({ low, high, tone }) => high <= 0 ? low < -20 && tone === night.short : high > 20
export const spills = t => shown(t) ? partsAt(t).filter(spilling).map(part => spillOf(part, t)) : []

const drawCard = (job, t, brush) => {
  const card = cardOf(job), tone = scale(night.zone, mix(0.4, 1, seen(job.name, t)))
  if (thickEnough(card)) brush.solid(card.at, card.half, { corner: 14, bevel: 8, tone: blend(white, tone, ease(job.out, 0.02, 0.35)) })
}

const drawPale = ({ name, u, z }, t, brush) => {
  let low = z
  for (const at of landings[name] ?? []) {
    const tall = layers[name] * rise * ease(t, at, at + 0.1) * (1 - leaving(t)), flash = ease(t, at, at + 0.05) * (1 - ease(t, at + 0.05, at + 0.6))
    if (!tall) return
    drawGlass(brush, onPage(u, half / unit, low + tall / 2), [half, half, tall / 2], scale(night.trade, 1 + flash * 1.6), 1, { stroke: 5, fill: 0.1 + flash * 0.5 })
    low += tall
  }
}

const drawUnknown = (t, brush) => {
  const deep = -levelOf(unknown, t) * rise / 2, fade = ease(t, 93.45, 93.6) * (1 - leaving(t))
  if (deep) brush.plate(onPage(seats[unknown], -0.1, -deep - 12), [half, 0, 0], [0, 0, deep], { stroke: 18, dash: 130, line: night.ink, edge: fade * mix(0.4, 1, seen(unknown, t)) })
}

export const drawJobs = (t, brush) => {
  partsAt(t).forEach(part => drawPart(part, t, brush))
  row(t).forEach(job => drawCard(job, t, brush))
  row(t).forEach(job => drawPale(job, t, brush))
  drawUnknown(t, brush)
}
