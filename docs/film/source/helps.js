import { seen } from './jobs.js'
import { seats } from './row.js'
import { drawUpright, upright } from './upright.js'
import { onPage } from './sheet.js'
import { night } from './tone.js'
import { ease } from './math.js'

export const helps = [
  { by: 'Guard', to: 'Freight', text: 'escorts 128 trips', aside: -2.6, low: -2800, from: 101.35, until: 101.95 },
  { by: 'Guard', to: 'Exchange', text: 'escorts 84', aside: 0.6, low: -3660, from: 101.6, until: 102.25 },
]
const front = -0.08, starts = -2260, ends = -1080
const lines = helps.map(help => ({ ...help, path: upright([seats[help.by] + help.aside, starts], [seats[help.to], ends], help.low, { v: front }) }))
const middle = (seats.Freight + seats.Guard) / 2
const words = { right: [1, 0, 0], up: [0, 0, 1], size: 420, face: 'bold', align: 0.5, tone: night.ink }

export const drawHelps = (t, brush) => lines.forEach(({ by, text, low, path, from, until }) => {
  const fade = seen(by, t) * (1 - ease(t, 104.0, 104.4))
  drawUpright(brush, path, 0, path.long * ease(t, from, until), night.ink, fade)
  brush.write(text, onPage(middle, front, low + 150), { ...words, fade: fade * ease(t, from + 0.05, from + 0.3) })
})

export const lightHelps = (a, b, brush) => lines.forEach(({ path, from, until }) => {
  const [p, q] = [a, b].map(t => path.at(path.long * ease(t, from, until)))
  if (a > from && a < until) brush.spark(...p, ...q, night.ink, 9, 60)
})
