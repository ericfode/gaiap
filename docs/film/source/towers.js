import { each, kinds } from './crowd.js'
import { unit, world } from './map.js'
import { back } from './ledger.js'
import { faction } from './faction.js'
import { night } from './tone.js'
import { says } from './clock.js'
import { covered } from './sheet.js'
import { blend, clamp, ease, floor, max, min, round } from './math.js'

export const grain = 1.5 * unit
export const wide = 12
const layer = wide * wide
const [ax, ay] = world(-36, 6), [bx] = world(26, 6)
export const bases = [[ax, ay], [bx, ay]]
export const top = each / layer * grain
const fates = ['more', 'less', 'lost', 'away', 'unknown']
const pillar = i => [bx + (24 + i * 24) * unit, ay - 14 * unit]
export const pillars = Object.fromEntries(fates.map((fate, i) => [fate, pillar(i)]))

export const cell = ([x, y], slot, out) => {
  out[0] = x + (slot % wide - wide / 2 + 0.5) * grain
  out[1] = y + (floor(slot / wide) % wide - wide / 2 + 0.5) * grain
  out[2] = (floor(slot / layer) + 0.5) * grain
}

const blocks = (from, to) => {
  const list = []
  let a = from
  while (a < to) {
    const z = floor(a / layer), row = floor(a / wide) % wide, col = a % wide, left = to - a
    if (!row && !col && left >= layer) {
      const n = floor(left / layer)
      list.push([0, 0, z, wide, wide, n])
      a += n * layer
    } else if (!col && left >= wide) {
      const n = min(floor(left / wide), wide - row)
      list.push([0, row, z, wide, n, 1])
      a += n * wide
    } else {
      const n = min(left, wide - col)
      list.push([col, row, z, n, 1, 1])
      a += n
    }
  }
  return list
}

const gone = kinds.filter(kind => kind.fate)
export const kept = gone[0].first
const heads = {}
for (const kind of gone) heads[kind.fate] = [min(heads[kind.fate]?.[0] ?? 1e9, kind.first), kind.first + kind.count]
export const ranges = heads
export const pillarSlot = light => ranges[light.kind.fate][1] - 1 - light.slot

const pourIn = [62.72, 66.72], pourHere = [63.3, 65.2], pourGone = [65.42, 66.72]
const lerp = ([from, to], x) => from + (to - from) * x
export const lands = ({ side, slot }) => !side ? lerp(pourIn, slot / each) : slot < kept ? lerp(pourHere, slot / kept) : lerp(pourGone, (slot - kept) / (each - kept))
export const flight = 0.95

const split = [70.3, 71.45]
export const parts = light => lerp(split, (each - 1 - light.slot) / (each - kept))
export const hop = 0.7

const homeward = [75.0, 77.0]
const emptied = 0.6
const rush = fate => fate === 'unknown' ? 40 : 2500
export const returns = ({ kind, side, slot }) => lerp(homeward, side && slot >= kept ? (slot - ranges[kind.fate][0]) / rush(kind.fate) * emptied : (each - slot) / each)

const cameBack = round(back.less / faction.light)
const filled = ([from, to], n, t) => floor(clamp((t - from) / (to - from)) * n)
const slotsLanded = (side, t) => !side ? filled(pourIn, each, t) : t < pourGone[0] ? filled(pourHere, kept, t) : kept + filled(pourGone, each - kept, t)
const slotsLeft = (side, t) => t < homeward[0] ? each : side ? min(kept, each - filled(homeward, each, t)) : each - filled(homeward, each, t)

const ranged = (kind, low, high) => blocks(max(low, kind.first), min(high, kind.first + kind.count))

const glow = fate => fate === 'away' ? 1.6 : 0.8

const standing = t => t >= pourIn[0] && t <= homeward[1]

const drawGrains = (t, brush, way, shown) => {
  const whole = each - filled(split, each - kept, t)
  for (const kind of kinds) {
    const high = min(slotsLanded(kind.side, t), slotsLeft(kind.side, t), kind.side ? whole : each)
    for (const box of ranged(kind, 0, high)) brush.stack(bases[kind.side], box, grain, wide, kind.grain, shown * glow(kind.fate), way)
  }
  for (const [fate, [low, high]] of Object.entries(ranges)) {
    const arrived = filled(split.map(x => x + hop), each - kept, t) - (each - high)
    const n = clamp(arrived, 0, high - low)
    const still = t < homeward[0] ? n : n - filled([homeward[0], lerp(homeward, emptied)], rush(fate), t)
    const { grain: tone } = kinds.find(kind => kind.fate === fate), gain = shown * glow(fate)
    const pile = (from, to, tone) => blocks(from, to).forEach(box => brush.stack(pillars[fate], box, grain, wide, tone, gain, way))
    if (fate !== 'less') pile(0, still, tone)
    else {
      pile(0, min(still, cameBack), tone)
      pile(cameBack, still, blend(tone, night.short, ease(t, says('gone', 2), says('gone', 2) + 0.4)))
    }
  }
}

export const drawTowers = (t, brush) => {
  if (standing(t)) drawGrains(t, brush, 1, 1)
}

export const mirrorTowers = (t, brush) => {
  if (standing(t)) brush.under(() => drawGrains(t, brush, -1, 1 - covered(t)))
}
