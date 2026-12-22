import { walls } from './platform.js'
import { bricks } from './twins.js'
import { onPage, shade, white } from './sheet.js'
import { posts } from './beats.js'
import { dark } from './tone.js'
import { add, blend, ease, mix, scale, sub, unit } from './math.js'

const sun = (way, size, tone) => ({ at: scale(unit(way), 1e5), size: size * 1e5, reach: 1e5, tone })

const overStation = t => ({
  lamp: sun(blend([0.95, -0.35, 0.16], [-0.42, -0.55, 0.72], ease(t, 17.35, 20)), 0.12, [1.15, 1.2, 1.3]),
  sky: [0.05, 0.06, 0.08], deep: [0.012, 0.014, 0.02], walls: walls(t), haze: mix(0.05, 0.1, ease(t, 35, 38) * (1 - ease(t, 50, 52))),
})

const bright = t => mix(0.2, 1, ease(t, 82.45, 83.3)) - ease(t, 88.1, 89.5) + ease(t, 108.6, 110.6) - ease(t, 121.3, 122.8)
const spots = [
  [83, 84.6, [66, 66, 82, 1]], [84.4, 86.8, [64, 25, 38, 0.95]], [105, 106, [66, 60, 82, 1]],
  [110.5, 111.2, [58, 31, 28, 0.95]], [112.3, 113, [58, 68, 38, 0.95]], [114.4, 116, [80, -14, 96, 1]],
]
const spot = t => spots.reduce((was, [from, to, next]) => blend(was, next, ease(t, from, to)), [52, 214, 200, 1.12])
const back = t => scale(dark, ease(t, 0.5, 5))
const overPage = t => {
  const [u, v, height, power] = spot(t), k = bright(t), high = height * 100
  return {
    lamp: { at: onPage(u, v, high), size: high * 0.075, reach: high, tone: scale([1, 0.965, 0.9], k * power) },
    sky: blend(back(t).map((x, i) => x / white[i]), [0.1, 0.103, 0.112], k), deep: scale([0.02, 0.02, 0.022], k), walls: posts(t), leaf: shade(t), hand: hand(t, onPage(u, v, high)), haze: mix(0.05, 0.007, ease(t, 82.3, 83.3) * k),
  }
}

const overTwins = t => ({ lamp: sun([-0.5, -0.8, 0.62], 0.1, [1.05, 1.1, 1.2]), sky: [0.06, 0.07, 0.09], deep: [0.02, 0.02, 0.03], walls: bricks(t), haze: 0.05 })

const bones = [
  [[0, 0, 0.1], [3, 3.58, 1.6], 0.35],
  [[2.4, 2.86, 1.3], [31, 37, 17], 0.95],
  [[5.4, 7.6, 3.6], [13.5, 9.6, 7], 2.5],
  [[13.5, 9.6, 7], [25, 1, 8], 3],
  [[5.6, 3.2, 3.4], [13, -3.5, 5.5], 2.6],
  [[13, -3.5, 5.5], [25, -7, 7], 3.6],
  [[16, -11, 2.6], [27, -13, 5], 3.7],
  [[27, -5, 8], [38, -15, 8], 8.6],
  [[38, -16, 8], [130, -78, 12], 7.6],
]
const hand = (t, lamp) => {
  const away = 1 - ease(t, 85.85, 86.62) + ease(t, 87.05, 87.85)
  if (away >= 1) return []
  const writes = 7 * ease(t, 86.6, 87.05)
  const over = ([u, v, lift]) => {
    const shade = onPage(71 + writes + u + away * 78, 20.6 + v - away * 52, 0)
    return add(shade, scale(sub(lamp, shade), lift * 100 / lamp[2]))
  }
  return bones.map(([from, to, wide]) => ({ from: over(from), to: over(to), wide: wide * 100 }))
}

const thick = t => ease(t, 34.5, 37) * (1 - ease(t, 44.5, 48.5)) / 26000 + ease(t, 89, 90.8) / 2600 * (1 - ease(t, 108, 109)) + ease(t, 96.2, 97.2) * (1 - ease(t, 98.6, 100)) / 1100

export const moodAt = t => {
  const mood = t < 60 ? overStation(t) : t < 97.5 || t >= 108 ? overPage(t) : overTwins(t)
  return { back: back(t), air: { tone: back(t), thick: thick(t) }, ...mood }
}
