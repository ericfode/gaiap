import { station } from './faction.js'
import { till } from './ledger.js'
import { bars, begins, perCredit, report } from './page.js'
import { onPage, page } from './sheet.js'
import { unit } from './map.js'
import { says } from './clock.js'
import { day, night } from './tone.js'
import { blend, ease, mix, range, scale, sum } from './math.js'

const starts = ['Came in', 'Still here', 'Gone'].map((name, i) => ({ name, at: says('all', i) }))
const high = 7 * unit
const falls = t => 1 - ease(t, 121.0, 122.1)

const heights = Object.fromEntries(report(0).map(row => [row.name, row.v - 3.7]))
const block = (name, from, to, at) => ({ u: (from + to) / 2, v: heights[name], half: [(to - from) / 2 * unit, 1.3 * unit], at })
const posted = starts.flatMap(({ name, at }) => {
  let u = begins(name)
  return bars[name].map(([tone, centi], k) => ({ tone, ...block(name, u, u += centi * perCredit, at - 0.05 + k * 0.1) }))
})
const rows = starts.map(({ name, at }) => block(name, begins(name), begins(name) + sum(bars[name], ([, centi]) => centi) * perCredit, at + 0.1))
const up = ({ at }, t) => high / 2 * ease(t, at, at + 0.55) * falls(t)

const credit = 1.5
const quay = { from: page[0] - till.cameIn * credit, v: 5.2 }
const wagon = station.tomorrow * credit
const drives = [says('all', 3) - 0.2, 120.62]
const tail = t => mix(-wagon * station.units - 12, page[0] + till.short * credit - wagon * station.units, 1 - (1 - ease(t, ...drives)) ** 1.6)
const rolls = t => t > drives[0] && falls(t) > 0.01
export const rush = (from, to) => rolls(from) ? (tail(to) - tail(from)) * unit : 0

const cars = t => rolls(t) ? range(station.units).map(j => ({ u: tail(t) + (j + 0.5) * wagon, half: [wagon / 2 * unit - 40, 2.1 * unit * falls(t), 3 * unit * falls(t)] })) : []

export const posts = t => {
  if (t < 116 || t > 122.2) return []
  const standing = rows.map(post => ({ at: onPage(post.u, post.v, up(post, t)), half: [...post.half, up(post, t)] })).filter(({ half }) => half[2] > 1)
  return [...standing, ...cars(t).map(({ u, half }) => ({ at: onPage(u, quay.v, half[2] + 60), half }))]
}

const front = { right: [1, 0, 0], up: [0, 1, 0], face: 'bold', tone: day.ink }
const ends = [...starts.slice(1).map(({ at }) => at), 119.3]
const drawNames = (t, brush) => starts.forEach(({ name, at }, i) => {
  brush.write(name, onPage(begins(name), heights[name] - 7.7, 8), { ...front, size: 7 * unit, fade: ease(t, at, at + 0.35) * (1 - ease(t, ends[i] - 0.15, ends[i] + 0.15)) })
})

const over = t => ease(t, 120.5, 120.9)
const drawOver = (t, brush) => {
  const w = over(t)
  if (!w) return
  const { u, half: [long, deep, tall] } = cars(t).at(-1), end = u + long / unit
  const reach = [(end - page[0]) / 2 * unit, deep, tall].map(x => x + 8 * w)
  const look = { corner: 130, bevel: 24, axis: 1, tone: blend(night.goods, night.short, w), glow: scale(night.short, 0.5 * w) }
  brush.solid(onPage((end + page[0]) / 2, quay.v, tall + 60), reach, look)
}

const number = { right: [1, 0, 0], up: [0, 0, 1], align: 0.5, face: 'heavy', even: true, tone: day.ink }
export const drawBeats = (t, brush) => {
  posted.forEach(post => {
    const h = up(post, t)
    if (h > 1) brush.solid(onPage(post.u, post.v, h), [...post.half, h], { corner: 12, bevel: 8, tone: scale(post.tone, 0.95), shine: 0.05 })
  })
  cars(t).forEach(({ u, half }) => {
    brush.solid(onPage(u, quay.v, half[2] + 60), half, { corner: 130, bevel: 24, axis: 1, tone: night.goods, shine: 0.06 })
    brush.write(`${station.tomorrow}`, onPage(u, quay.v - 2.13 * falls(t), half[2] * 0.62), { ...number, size: 380 * falls(t) })
  })
  if (rolls(t)) drawOver(t, brush)
  drawNames(t, brush)
}
