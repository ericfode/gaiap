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
  { ...place(exchange), text: `room for ${exchange.ships} ships`, above: 110, last: 107.0 },
  { ...place(freight), text: `room for ${freight.ships} ships`, above: 500, last: 107.6 },
]
const dashed = { stroke: 30, dash: 180, gap: 0.45, line: night.ink }
const words = { right: [1, 0, 0], up: [0, 0, 1], size: 260, face: 'bold', align: 0.5, tone: night.ink }

const drawSign = ({ u, low, high, text, above, last }, t, brush) => {
  const stays = 1 - leaving(t), grown = ease(t, opens, opens + 0.4) * stays, tall = high / 2 * grown
  const middle = low * stays + tall, look = { ...dashed, edge: 0.95 * grown }
  brush.plate(onPage(u, -0.1, middle), [half, 0, 0], [0, 0, tall], look)
  brush.plate(onPage(u + edge + 0.1, edge, middle), [0, half, 0], [0, 0, tall], look)
  brush.write(text, onPage(u + 0.5, 0, low + high + above), { ...words, fade: span(t, opens, last, 0.4, 0.4) })
}

export const drawRoom = (t, brush) => signs.forEach(sign => drawSign(sign, t, brush))
