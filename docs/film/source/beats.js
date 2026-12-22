import { bars, begins, perCredit, report } from './page.js'
import { onPage } from './sheet.js'
import { unit } from './map.js'
import { says } from './clock.js'
import { day } from './tone.js'
import { ease, scale, span } from './math.js'

const starts = ['Came in', 'Still here', 'Gone'].map((name, i) => ({ name, at: says('all', i) }))
const high = 7 * unit
const falls = t => 1 - ease(t, 121.0, 122.1)

const heights = Object.fromEntries(report.map(row => [row.name, row.v - 3.7]))
const block = (name, from, to, at) => ({ u: (from + to) / 2, v: heights[name], half: [(to - from) / 2 * unit, 1.3 * unit], at })
const posted = starts.flatMap(({ name, at }) => {
  let u = begins(name)
  return bars[name].map(([tone, centi], k) => ({ tone, ...block(name, u, u += centi * perCredit, at - 0.05 + k * 0.1) }))
})
const up = ({ at }, t) => high / 2 * ease(t, at, at + 0.55) * falls(t)

export const posts = t => posted.map(post => ({ at: onPage(post.u, post.v, up(post, t)), half: [...post.half, up(post, t)] })).filter(({ half }) => half[2] > 1)

const front = { right: [1, 0, 0], up: [0, 1, 0], face: 'bold', tone: day.ink, size: 7 * unit }
const ends = [...starts.slice(1).map(({ at }) => at + 0.25), 120.6]
const drawNames = (t, brush) => starts.forEach(({ name, at }, i) => {
  brush.write(name, onPage(begins(name), heights[name] - 7.7, 8), { ...front, fade: span(t, at + 0.15, ends[i], 0.35, 0.3) })
})

export const drawBeats = (t, brush) => {
  posted.forEach(post => {
    const h = up(post, t)
    if (h > 1) brush.solid(onPage(post.u, post.v, h), [...post.half, h], { corner: 12, bevel: 8, tone: scale(post.tone, 0.95), shine: 0.05 })
  })
  drawNames(t, brush)
}
