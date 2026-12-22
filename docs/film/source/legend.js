import { centre, unit, world } from './map.js'
import { dark, night } from './tone.js'
import { abs, scale, span } from './math.js'

const [cx, cy] = centre
const inside = scale(night.zone, 0.8)
const words = [
  { text: 'Owners', at: world(-109, 66), size: 14, tone: night.fund, pad: dark },
  { text: 'Sales', at: world(70, 80), size: 14, tone: night.trade, pad: dark },
  { text: 'Lost', at: world(102, -56), size: 14, tone: night.short, pad: dark },
  { text: 'Cash', at: world(cx + 12.5, cy - 28), size: 11, tone: night.ink, pad: inside },
  { text: 'Goods', at: world(cx, cy + 20), size: 11, tone: night.goods, pad: inside },
  { text: 'Ships', at: world(cx, cy), size: 12.5, tone: night.build },
]

const shown = t => span(t, 49.85, 52.6, 0.35, 0.4)
const deep = 2.6 * unit
const reach = ({ text, size }, brush) => (brush.width(text) * size / 2 + 1.8) * unit

export const veil = (t, brush) => {
  const fade = shown(t), pads = fade ? words.filter(({ pad }) => pad).map(word => [...word.at, reach(word, brush)]) : []
  return (x, y) => pads.some(([px, py, wide]) => abs(x - px) < wide && abs(y - py) < deep) ? fade : 0
}

export const drawLegend = (t, brush) => words.forEach(word => {
  const { text, at: [x, y], tone, pad } = word, size = word.size * unit, fade = shown(t)
  if (pad) brush.plate([x, y, 14], [reach(word, brush), 0, 0], [0, deep, 0], { fill: pad, fade })
  brush.write(text, [x, y - 0.35 * size, 16], { size, right: [1, 0, 0], up: [0, 1, 0], align: 0.5, tone, fade })
})
