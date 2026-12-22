import { faction } from './faction.js'
import { amount } from './ledger.js'
import { centre, half, loops, unit, world } from './map.js'
import { drawGlass } from './glass.js'
import { drawRail } from './rail.js'
import { grain } from './row.js'
import { fromPaper, thickEnough } from './rising.js'
import { onPage, shrink, small } from './sheet.js'
import { track } from './track.js'
import { night } from './tone.js'
import { blend, ease, floor, hypot, max, min, mix, range, scale, span } from './math.js'

const { holds, stays, foundry } = faction.wallet
const size = 0.75
const loop = loops.cash
const [mx, my] = world(...centre)
const wide = 40 * unit, deep = 28 * unit, cut = 13 * unit
const [stage, home] = [onPage(68, 60), shrink([mx, my, 0])]

const folds = t => ease(t, 116.6, 117.15)
const sizeAt = t => mix(size, small, folds(t))
const placed = t => {
  const middle = blend(stage, home, folds(t)), k = sizeAt(t)
  return (x, y, z = 0) => [middle[0] + x * k, middle[1] + y * k, z * k]
}

const gate = 5300
const branch = track([[-wide, 0], [-wide, cut - deep], [cut - wide, -deep], [gate, -deep]], 8 * unit)
const leaves = branch.long - gate + wide - cut
const start = loop.long / 4 * 3
const around = s => {
  const { x, y } = loop.at((start - s + loop.long * 2) % loop.long)
  return [x - mx, y - my]
}
const away = s => {
  const { x, y } = branch.at(s)
  return [x, y]
}

const rows = 8, pitch = 30 / size, wagons = 6, coupling = 440 / size
const each = stays / faction.light
const behind = n => floor(n / rows) * pitch + floor(n / each * wagons) * coupling
const long = behind(each - 1)
const beside = n => (n % rows - (rows - 1) / 2) * 24 / size
const ride = (from, to, way, at) => ({ from, way, at, pace: (way + long) / (to - from) })
const again = ride(113.0, 114.7, loop.long, around), onward = ride(114.8, 116.5, branch.long, away)
const run = ({ from, pace }, n, t) => (t - from) * pace - behind(n)
const past = (trip, t, far) => range(each).filter(n => run(trip, n, t) >= far).length

const foot = [15, 16], layer = foot[0] * foot[1]
const reach = foot.map(x => x * grain / size / 2)
const tall = count => count / layer * grain / size
export const purse = t => 2 * each - past(again, t, 0) + past(again, t, loop.long) - past(onward, t, 0)
export const built = t => past(onward, t, branch.long)
const wallet = [-wide, 0], yard = [gate + reach[0], -deep]
const shown = t => 1 - ease(t, 116.6, 116.95)
const risen = t => ease(t, 112.1, 112.75) * shown(t)

const pile = (count, [x, y], t) => {
  const k = sizeAt(t) * (1 - ease(t, 116.65, 117.0)), high = tall(count) / 2 * risen(t)
  return { at: placed(t)(x, y, high * k / sizeAt(t) + 3), half: [...reach, high].map(x => x * k) }
}
const drawPile = (count, spot, tone, t, brush) => {
  const heap = pile(count, spot, t)
  if (thickEnough(heap)) brush.grains(heap.at, heap.half, { grain: grain / size * sizeAt(t), ...fromPaper(heap, tone, 0.6) })
}
export const heaps = t => {
  if (t < 112.1 || t > 117) return []
  return [pile(purse(t), wallet, t), pile(built(t), yard, t)].filter(thickEnough)
}

const floors = foundry / stays
const drawFoundry = (t, brush) => {
  const k = sizeAt(t), high = tall(each) / 2, spot = placed(t)
  range(floors).forEach(i => {
    const w = ease(t, 114.5 + i * 0.12, 115.0 + i * 0.12) * shown(t)
    if (w) drawGlass(brush, spot(...yard, high * (2 * i + 1) + 4), [reach[0] + 6, reach[1] + 6, high].map(x => x * k), night.build, w, { stroke: 26 * k / size, fill: 0.12 })
  })
}

const drawTracks = (t, brush) => {
  const spot = placed(t), k = sizeAt(t), seen = ease(t, 112.2, 112.9) * (1 - ease(t, 117.0, 117.3))
  const on = at => s => spot(...at(s), 10)
  drawRail(brush, on(around), 0, loop.long, { step: 130, half: half * k, tone: scale(night.ink, 0.3), fade: seen })
  const to = mix(leaves, branch.long, ease(t, 114.3, 114.9))
  if (to > leaves) drawRail(brush, on(away), leaves, to, { step: 130, half: half * k, tone: scale(night.build, 0.7), fade: seen * shown(t) })
}

const front = { right: [1, 0, 0], up: [0, 0, 1], align: 0.5 }
const whole = centi => amount(centi, 0)
const labels = [
  { from: 112.35, to: 114.95, at: [wallet[0], reach[1], tall(2 * each)], lines: [['Wallet', 1790, 500, 'bold'], [whole(holds), 680, 900, 'heavy']] },
  { from: 113.0, to: 116.8, at: [800, -1950, 0], lines: [['Fuel and stock', 1080, 480, 'bold'], [whole(stays), 90, 850, 'heavy']] },
  {
    from: 114.6, to: 116.8, at: [yard[0] + reach[0], yard[1] + reach[1], tall(floors * each)], align: 1,
    lines: [['Second Foundry', 2080, 500, 'bold'], [`${whole(stays)} of ${whole(foundry)}`, 1110, 740, 'heavy'], ['projected', 400, 440, 'bold', night.soft]],
  },
]
const drawLabel = ({ from, to, at: [x, y, z], lines, ...look }, t, brush) => {
  const fade = span(t, from, to, 0.3, 0.25), spot = placed(t)
  lines.forEach(([text, high, size, face, tone = night.ink]) => brush.write(text, spot(x, y, z + high), { ...front, size, face, tone, fade, ...look }))
}

export const drawWheel = (t, brush) => {
  drawTracks(t, brush)
  drawPile(purse(t), wallet, night.ink, t, brush)
  drawPile(built(t), yard, night.build, t, brush)
  drawFoundry(t, brush)
  labels.forEach(label => drawLabel(label, t, brush))
}

const seat = (trip, n, t) => {
  const s = run(trip, n, t)
  if (s <= 0 || s >= trip.way) return null
  const [x, y] = trip.at(s), [a, b] = trip.at(max(0, s - 2)), far = hypot(x - a, y - b) || 1, d = beside(n)
  const tone = trip === onward ? blend(night.ink, night.build, ease(s, leaves - 800, leaves + 1200)) : night.ink
  return { spot: [x + (y - b) / far * d, y - (x - a) / far * d, 60], tone, out: ease(min(s, trip.way - s), 0, 2500) }
}
export const lightWheel = (a, b, brush) => {
  const spot = placed(a), later = placed(b)
  for (const trip of [again, onward]) for (let n = 0; n < each; n++) {
    const p = seat(trip, n, a), q = seat(trip, n, b)
    if (p && q) brush.spark(...spot(...p.spot), ...later(...q.spot), p.tone, 1.9, 11)
  }
}

const height = 260
const gleam = (at, tone, gain) => ({ at: at.with(2, height), tone: scale(tone, gain * height * height) })
export const gleams = t => {
  if (t < 113 || t > 117) return []
  const spot = placed(t), dim = shown(t), middles = range(wagons).map(k => floor((k + 0.5) * each / wagons))
  const train = [again, onward].flatMap(trip => middles.map(n => seat(trip, n, t))).filter(Boolean)
  const door = [gate - 200, -deep], full = built(t) / each
  return [...train.map(({ spot: at, tone, out }) => gleam(spot(...at), tone, 0.8 * out * dim)), ...full ? [gleam(spot(...door), night.build, 0.6 * full * dim)] : []]
}
