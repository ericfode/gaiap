import { walls } from './platform.js'
import { onPage, shade, white } from './sheet.js'
import { posts } from './beats.js'
import { spills, stands } from './jobs.js'
import { flares } from './edge.js'
import { lying, shines } from './pair.js'
import { gleams, heaps } from './wheel.js'
import { dark } from './tone.js'
import { blend, ease, mix, scale, unit } from './math.js'

const sun = (way, size, tone) => ({ at: scale(unit(way), 1e5), size: size * 1e5, reach: 1e5, tone })

const overStation = t => ({
  lamp: sun(blend([0.95, -0.35, 0.16], [-0.42, -0.55, 0.72], ease(t, 17.35, 20)), 0.12, [1.15, 1.2, 1.3]),
  sky: [0.05, 0.06, 0.08], deep: [0.012, 0.014, 0.02], walls: walls(t), haze: mix(0.05, 0.1, ease(t, 35, 38) * (1 - ease(t, 50, 52))),
})

const bright = t => mix(0.2, 1, ease(t, 82.45, 83.3)) - ease(t, 121.3, 122.8)
const spots = [
  [83, 84.6, [66, 66, 82, 1, 1]], [84.6, 86.2, [52, -42, 64, 1.5, 1]], [85.9, 86.7, [52, -42, 64, 0.3, 0.8]], [87.7, 88.9, [52, -42, 64, 1.9, 1]],
  [101.7, 102.5, [52, -42, 64, 0.95, 0.7]], [104.3, 105.4, [40, -42, 64, 1.6, 1]], [107.45, 108.5, [60, 14, 34, 0.14, 0.1]],
  [111.1, 112.4, [104, 14, 44, 0.1, 0.1]], [116.1, 117.3, [80, -14, 96, 1, 1]],
]
const spot = t => spots.reduce((was, [from, to, next]) => blend(was, next, ease(t, from, to)), [52, 214, 200, 1.12, 1])
const below = t => t > 87 && t < 116 ? [{ at: onPage(80, 56.5, -4), half: [8000, 5650, 1] }] : []
const back = t => scale(dark, ease(t, 0.5, 5))
const overPage = t => {
  const [u, v, height, power, air] = spot(t), k = bright(t), high = height * 100
  return {
    lamp: { at: onPage(u, v, high), size: high * 0.075, reach: high, tone: scale([1, 0.965, 0.9], k * power) },
    sky: scale(blend(back(t).map((x, i) => x / white[i]), [0.1, 0.103, 0.112], k), air), deep: scale([0.02, 0.02, 0.022], k),
    walls: [...posts(t), ...stands(t), ...lying(t), ...heaps(t), ...below(t)],
    spills: [...spills(t), ...flares(t), ...shines(t), ...gleams(t)],
    leaf: shade(t), thin: t < 84 ? [1, 1, 1] : [2.3, 1.55, 0.85], haze: mix(0.05, 0.007, ease(t, 82.3, 83.3) * k),
  }
}

const thick = t => ease(t, 34.5, 37) * (1 - ease(t, 44.5, 48.5)) / 26000

export const moodAt = t => {
  const mood = t < 60 ? overStation(t) : overPage(t)
  return { back: back(t), air: { tone: back(t), thick: thick(t) }, ...mood }
}
