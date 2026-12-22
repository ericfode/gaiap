import { bases, grain, kept, pillars, ranges, top, wide } from './towers.js'
import { amount, back, gone, totals } from './ledger.js'
import { each } from './crowd.js'
import { faction } from './faction.js'
import { lamp, night } from './tone.js'
import { says } from './clock.js'
import { ease, mix, scale, span } from './math.js'

const reach = wide * grain / 2
const tall = share => share / each * top
const shown = (t, id, k, end) => span(t, says(id, k) - 0.05, end, 0.3, 0.4)

const [left, right] = bases
const beside = ([x, y], side, z) => [x + side * (reach + 420), y - reach, z]

const drawNames = (t, brush, camera) => {
  const name = (text, at, align, fade, dx = 0) => brush.label(camera, text, at, { size: 74, dx, dy: -24, align, face: 'bold', tone: night.ink, fade })
  name('Came in', beside(left, -1, top * 0.5), 1, shown(t, 'equal', 0, 65.5), -230 * (1 - ease(t, 62.6, 63.7)))
  name('Still here', beside(right, 1, tall(kept) * 0.5), 0, span(t, 64.05, 69.9, 0.3, 0.4) * (1 - ease(t, 66.75, 67)))
  name('Gone', beside(right, 1, tall((kept + each) / 2)), 0, shown(t, 'equal', 1, 67.0))
}

const drawLine = (t, brush, camera) => {
  const drawn = ease(t, says('equal', 2) - 0.12, says('equal', 2) + 0.55), fade = 1 - ease(t, 69.7, 70.3)
  if (!drawn || !fade) return
  const middle = (left[0] + right[0]) / 2, half = ((right[0] - left[0]) / 2 + reach + 900) * drawn
  brush.plate([middle, left[1] - reach - 8, top + 14], [half, 0, 0], [0, 0, 16], { fill: scale(night.ink, 1.4), fade })
  const words = ease(t, says('equal', 2) + 0.15, says('equal', 2) + 0.6) * fade
  const [whole, cents] = amount(totals.cameIn, 2).split('.')
  const size = 96, at = [middle, left[1] - reach, top], look = { size, dy: 34, even: true, face: 'heavy', fade: words }
  const wideWhole = brush.width(`${whole}.`, 'heavy', true), full = wideWhole + brush.width(cents, 'heavy', true)
  brush.label(camera, `${whole}.`, at, { ...look, dx: -full / 2 * size, tone: night.ink })
  const glow = ease(t, 67.5, 68.0)
  brush.label(camera, cents, at, { ...look, dx: (wideWhole - full / 2) * size, tone: night.ink.map((x, i) => mix(x, lamp[i] * 1.6, glow)) })
}

const frame = (brush, [x, y], low, high, tone, fade) => {
  const z = (low + high) / 2, half = (high - low) / 2, look = { stroke: 30, line: scale(tone, 1.5), edge: fade, fill: tone, fade: 0.2 * fade }
  brush.plate([x, y - reach, z], [reach, 0, 0], [0, 0, half], look)
  brush.plate([x - reach, y, z], [0, reach, 0], [0, 0, half], look)
  brush.plate([x + reach, y, z], [0, reach, 0], [0, 0, half], look)
  brush.plate([x, y, high], [reach, 0, 0], [0, reach, 0], look)
}

const lights = centi => centi / faction.light
const high = fate => tall(ranges[fate][1] - ranges[fate][0])
const over = ([x, y], z) => [x, y + reach, z]
const more = says('gone', 1), less = says('gone', 2)
const spent = tall(lights(gone.more)), got = tall(lights(back.more))
const piles = [
  { lines: ['Unexplained'], at: over(pillars.unknown, high('unknown')), from: 71.2, dx: 100 },
  { lines: ['Lost'], at: over(pillars.lost, high('lost')), from: 71.4 },
  { lines: ['Still here'], at: beside(right, -1, tall(kept) * 0.5), from: 71.6, dy: -22, align: 1 },
  { lines: ['On its way'], at: beside(right, -1, tall(kept) - grain / 2), from: 71.8, dy: -22, align: 1 },
  { lines: ['Came back', 'as more'], at: over(pillars.more, got), from: more },
  { lines: ['Came back', 'as less'], at: over(pillars.less, high('less')), from: less, dx: 30 },
]
const drawPile = ({ lines, at, from, dx = 0, dy = 34, align = 0.5 }, t, brush, camera) => lines.toReversed().forEach((text, i) => {
  brush.label(camera, text, at, { size: 64, dx, dy: dy + i * 66, align, face: 'bold', tone: night.ink, fade: span(t, from, 75.45, 0.3, 0.3) })
})

const drawReturns = (t, brush, camera) => {
  const out = 1 - ease(t, 74.95, 75.3), grown = ease(t, more, more + 0.7)
  if (grown && out) frame(brush, pillars.more, spent, mix(spent + 40, got, grown), night.trade, out * ease(t, more, more + 0.3))
  piles.forEach(pile => drawPile(pile, t, brush, camera))
}

export const drawBalance = (t, brush, camera) => brush.through(() => {
  drawNames(t, brush, camera)
  drawLine(t, brush, camera)
  drawReturns(t, brush, camera)
})
