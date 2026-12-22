import { faction } from './faction.js'
import { resultOf } from './ledger.js'
import { half, leaving, rise, seats } from './row.js'
import { onPage } from './sheet.js'
import { unit } from './map.js'
import { night } from './tone.js'
import { ease, span } from './math.js'

const [exchange, freight] = faction.plan.room
const opens = 104.8
const place = ({ name, ships, each }) => ({ u: seats[name], low: resultOf(name) * rise, high: ships * each * rise })
const edge = half / unit
const signs = [
  { ...place(exchange), lines: [`room for ${exchange.ships} ships`], aside: edge + 8, align: 0, last: 107.0 },
  { ...place(freight), lines: ['room', `for ${freight.ships}`], aside: -edge - 1.5, align: 1, last: 107.6 },
]
const dashed = { stroke: 30, dash: 180, gap: 0.45, line: night.ink }
const words = { right: [1, 0, 0], up: [0, 0, 1], size: 420, face: 'bold', tone: night.ink }

const drawSign = ({ u, low, high, lines, aside, align, last }, t, brush) => {
  const stays = 1 - leaving(t), grown = ease(t, opens, opens + 0.4) * stays, tall = high / 2 * grown
  const middle = low * stays + tall, look = { ...dashed, edge: 0.95 * grown }
  brush.plate(onPage(u, -0.1, middle), [half, 0, 0], [0, 0, tall], look)
  brush.plate(onPage(u + edge + 0.1, edge, middle), [0, half, 0], [0, 0, tall], look)
  lines.forEach((text, i) => brush.write(text, onPage(u + aside, 0, low + high - 300 - i * 450), { ...words, align, fade: span(t, opens, last, 0.4, 0.4) }))
}

export const drawRoom = (t, brush) => signs.forEach(sign => drawSign(sign, t, brush))
