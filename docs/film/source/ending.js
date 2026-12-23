import { says } from './clock.js'
import { onPage, page } from './sheet.js'
import { lamp, night } from './tone.js'
import { unit } from './map.js'
import { blend, ease, exp, mix, scale, sqrt } from './math.js'

const words = [['Generally', 122.87], ['Accepted', 123.55], ['Interstellar', 124.1], ['Accounting', 124.82], ['Practices', 125.3]]
const stops = words.map(([word, at], i) => ({ word, at, u: 11 + i * 31.5 }))
const last = stops.at(-1).u
const spot = u => onPage(u, 0, 0)

const rolls = [125.9, 128.5]
const creditAt = t => mix(0, last, ease(t, ...rolls))
const shown = t => ease(t, 121.6, 122.7)

const slant = sqrt(0.5)
const flat = { right: [1, 0, 0], up: [0, 0, 1] }
const steep = { right: [slant, 0, slant], up: [-slant, 0, slant] }
const size = 1280

const drawBar = (brush, from, to, tone, fade, thick) =>
  brush.plate(spot((from + to) / 2), [(to - from) / 2 * unit, 0, 0], [0, 0, thick], { fill: tone, fade })

const drawStop = (t, brush, { word, at, u }, seen) => {
  const on = ease(t, at - 0.06, at + 0.35), warm = exp(-(((creditAt(t) - u) / 9) ** 2)) * ease(t, 125.9, 126.3)
  if (!on) return
  brush.plate(spot(u), [250 * on, 0, 0], [0, 0, 250 * on], { corner: 1e6, stroke: 95, line: blend(night.ink, scale(lamp, 1.5), warm), edge: seen, fill: night.ground, fade: seen })
  const start = onPage(u + 1.2, 0, 430), step = brush.width(word[0], 'heavy') * size * slant
  brush.write(word[0], start, { ...steep, size, face: 'heavy', tone: blend(scale(night.ink, 1.1), scale(lamp, 1.7), warm), fade: on * seen })
  brush.write(word.slice(1), [start[0] + step, start[1], start[2] + step], { ...steep, size, face: 'plain', tone: blend(night.soft, lamp, warm * 0.7), fade: on * seen })
}

const below = (brush, text, z, look) => brush.write(text, onPage(0, 0, z), { ...flat, ...look })
const drawCall = (t, brush) => {
  const asked = says('end', 1), small = ease(t, 127.3, 127.8)
  below(brush, 'Now open your own books', -1950, { size: 1270, face: 'heavy', tone: night.ink, fade: ease(t, asked - 0.05, asked + 0.4) })
  below(brush, 'github.com/ericfode/gaiap', -3050, { size: 720, face: 'bold', tone: night.ink, fade: small })
  below(brush, 'Draft 0.2. Every amount in this film is invented.', -3900, { size: 600, face: 'plain', tone: night.soft, fade: small })
}

export const drawEnding = (t, brush) => {
  const seen = shown(t), here = creditAt(t)
  if (!seen) return
  drawBar(brush, 0, page[0], scale(night.ink, 0.75), seen, 34)
  if (here > 0.1) drawBar(brush, 0, here, night.trade, seen, 74)
  stops.forEach(stop => drawStop(t, brush, stop, seen))
  drawCall(t, brush)
}

export const lightEnding = (a, b, brush) => {
  const born = ease(a, rolls[0] - 0.5, rolls[0])
  if (!born) return
  const p = spot(creditAt(a)), q = spot(creditAt(b))
  brush.spark(p[0], p[1] - 20, p[2], q[0], q[1] - 20, q[2], lamp, 26 * born, 110)
}
