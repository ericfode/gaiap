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
const size = 0.6
const loop = loops.cash
const [mx, my] = world(...centre)
const wide = 40 * unit, deep = 28 * unit, cut = 13 * unit
const [stage, home] = [onPage(124, 50), shrink([mx, my, 0])]

const folds = t => ease(t, 116.15, 117.25)
const sizeAt = t => mix(size, small, folds(t))
const placed = t => {
  const middle = blend(stage, home, folds(t)), k = sizeAt(t)
  return (x, y, z = 0) => [middle[0] + x * k, middle[1] + y * k, z * k]
}

const gate = 5000
const branch = track([[-wide, 0], [-wide, cut - deep], [cut - wide, -deep], [wide - cut, -deep], [wide, cut - deep], [wide, gate]], 8 * unit)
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
const again = ride(112.5, 114.2, loop.long, around), onward = ride(114.3, 116.0, branch.long, away)
const run = ({ from, pace }, n, t) => (t - from) * pace - behind(n)
const past = (trip, t, far) => range(each).filter(n => run(trip, n, t) >= far).length

const foot = [15, 16], layer = foot[0] * foot[1]
const reach = foot.map(x => x * grain / size / 2)
const tall = count => count / layer * grain / size
export const purse = t => 2 * each - past(again, t, 0) + past(again, t, loop.long) - past(onward, t, 0)
export const built = t => past(onward, t, branch.long)
const yard = gate + reach[1]
const shown = t => 1 - ease(t, 116.1, 116.6)
const risen = t => ease(t, 111.3, 112.05) * shown(t)

const pile = (count, [x, y], t) => {
  const k = sizeAt(t) * (1 - ease(t, 116.3, 116.7)), high = tall(count) / 2 * risen(t)
  return { at: placed(t)(x, y, high * k / sizeAt(t) + 3), half: [...reach, high].map(x => x * k) }
}
const drawPile = (count, spot, tone, t, brush) => {
  const heap = pile(count, spot, t)
  if (thickEnough(heap)) brush.grains(heap.at, heap.half, { grain: grain / size * sizeAt(t), ...fromPaper(heap, tone, 0.6) })
}
export const heaps = t => {
  if (t < 111.3 || t > 117) return []
  return [pile(purse(t), [-wide, 0], t), pile(built(t), [wide, yard], t)].filter(thickEnough)
}

const floors = foundry / stays
const drawFoundry = (t, brush) => {
  const k = sizeAt(t), high = tall(each) / 2, spot = placed(t)
  range(floors).forEach(i => {
    const w = ease(t, 113.9 + i * 0.12, 114.4 + i * 0.12) * shown(t)
    if (w) drawGlass(brush, spot(wide, yard, high * (2 * i + 1) + 4), [reach[0] + 6, reach[1] + 6, high].map(x => x * k), night.build, w, { stroke: 26 * k / size, fill: 0.12 })
  })
}

const drawTracks = (t, brush) => {
  const spot = placed(t), k = sizeAt(t), seen = ease(t, 111.0, 112.0) * (1 - ease(t, 116.8, 117.3))
  const on = at => s => spot(...at(s), 10)
  drawRail(brush, on(around), 0, loop.long, { step: 130, half: half * k, tone: scale(night.ink, 0.3), fade: seen })
  const from = loop.long / 2 + deep - cut, to = mix(from, branch.long, ease(t, 113.8, 114.5))
  if (to > from) drawRail(brush, on(away), from, to, { step: 130, half: half * k, tone: scale(night.build, 0.7), fade: seen * shown(t) })
}

const front = { right: [1, 0, 0], up: [0, 0, 1], align: 0.5, tone: night.ink }
const write = (brush, text, at, look) => brush.write(text, at, { ...front, ...look })
const writePaid = (brush, count, at, look) => {
  const paid = amount(count * faction.light, 2), price = ` of ${amount(foundry, 2)}`
  const [full, rest] = [amount(stays, 2), price].map(text => brush.width(text, look.face) * look.size)
  const seam = [at[0] + (full - rest) / 2, at[1], at[2]]
  write(brush, paid, seam, { ...look, align: 1, even: count < each })
  write(brush, price, seam, { ...look, align: 0 })
}
const drawWords = (t, brush) => {
  const spot = placed(t), left = [-wide, reach[1]], right = [wide, yard]
  const have = span(t, 111.62, 112.95, 0.3, 0.3), next = span(t, 114.5, 116.4, 0.4, 0.3), kept = span(t, 112.85, 114.4, 0.3, 0.3)
  write(brush, 'Wallet', spot(...left, tall(2 * each) + 1400), { size: 360, face: 'bold', fade: have })
  write(brush, amount(holds, 2), spot(...left, tall(2 * each) + 560), { size: 500, face: 'heavy', fade: have })
  write(brush, 'Next round', spot(450, 250, 20), { size: 350, up: [0, 1.5, 0], face: 'bold', fade: kept })
  write(brush, amount(stays, 2), spot(450, -750, 20), { size: 500, up: [0, 1.5, 0], face: 'heavy', fade: kept })
  const over = z => spot(...right, tall(floors * each) + z)
  write(brush, 'Second Foundry', over(2110), { size: 420, face: 'bold', fade: next })
  writePaid(brush, built(t), over(1110), { size: 520, face: 'heavy', fade: next })
  write(brush, 'projected', over(440), { size: 340, face: 'bold', tone: night.soft, fade: next })
}

export const drawWheel = (t, brush) => {
  drawTracks(t, brush)
  drawPile(purse(t), [-wide, 0], night.ink, t, brush)
  drawPile(built(t), [wide, yard], night.build, t, brush)
  drawFoundry(t, brush)
  drawWords(t, brush)
}

const seat = (trip, n, t) => {
  const s = run(trip, n, t)
  if (s <= 0 || s >= trip.way) return null
  const [x, y] = trip.at(s), [a, b] = trip.at(max(0, s - 2)), far = hypot(x - a, y - b) || 1, d = beside(n)
  const tone = trip === onward ? blend(night.ink, night.build, ease(s, loop.long / 2, loop.long / 2 + deep)) : night.ink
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
  if (t < 112.5 || t > 117) return []
  const spot = placed(t), dim = shown(t), middles = range(wagons).map(k => floor((k + 0.5) * each / wagons))
  const train = [again, onward].flatMap(trip => middles.map(n => seat(trip, n, t))).filter(Boolean)
  const front = [wide, gate - 200], full = built(t) / each
  return [...train.map(({ spot: at, tone, out }) => gleam(spot(...at), tone, 0.8 * out * dim)), ...full ? [gleam(spot(...front), night.build, 0.6 * full * dim)] : []]
}
