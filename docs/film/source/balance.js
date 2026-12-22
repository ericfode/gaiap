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
const drawReturns = (t, brush, camera) => {
  const more = says('gone', 1), less = says('gone', 2), out = 1 - ease(t, 74.7, 75.05)
  const grown = ease(t, more, more + 0.7)
  const spent = tall(lights(gone.more)), got = tall(lights(back.more)), full = tall(lights(gone.less))
  if (grown && out) frame(brush, pillars.more, spent, mix(spent + 40, got, grown), night.trade, out * ease(t, more, more + 0.3))
  const word = (text, [x, y], z, fade, dy = 74) => brush.label(camera, text, [x - reach, y + reach, z], { size: 84, dy, face: 'bold', tone: night.ink, fade })
  const high = fate => tall(ranges[fate][1] - ranges[fate][0])
  word('Lost', pillars.lost, high('lost'), span(t, 71.32, 72.35, 0.2, 0.25), 60)
  word('On its way', pillars.away, high('away'), span(t, 71.32, 72.6, 0.2, 0.25), 60)
  word('Came back as more', pillars.more, got, span(t, more, less + 0.1, 0.35, 0.3), 46)
  word('Came back as less', pillars.less, full, span(t, less, 75.3, 0.35, 0.25))
}

export const drawBalance = (t, brush, camera) => brush.through(() => {
  drawNames(t, brush, camera)
  drawLine(t, brush, camera)
  drawReturns(t, brush, camera)
})
