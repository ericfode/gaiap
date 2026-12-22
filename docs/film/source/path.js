import { between } from './camera.js'
import { atan2, clamp, ease, mix, PI, range, sin, sum, tan } from './math.js'
import { ride, trunk } from './station.js'
import { world } from './map.js'
import { onPage } from './sheet.js'

const gazes = range(400).map(i => (i + 0.5) / 400).map(k => ({ late: mix(-0.5, 0.7, k), weight: sin(k * PI) ** 2 }))
const heading = t => {
  const ways = gazes.map(({ late, weight }) => ({ weight, way: trunk.at(clamp(ride(t + late) + 2, 0, trunk.long)) }))
  return atan2(sum(ways, ({ weight, way }) => way.dx * weight), sum(ways, ({ weight, way }) => way.dy * weight)) * 180 / PI
}
const lean = t => (heading(t - 0.1) - heading(t + 0.1)) * 0.65
const follow = t => {
  const spot = trunk.at(ride(t - 0.05))
  return { look: [spot.x, spot.y, 0.5], far: 5.2, turn: heading(t), roll: lean(t), tilt: 11, view: 42, lift: -0.16 }
}

const start = trunk.at(0)
const first = t => ({ look: [start.x, start.y, 0.4], far: 15 + (4.9 - t) * 0.4, turn: 34, tilt: 7, view: 34 })

const on = (x, y, z) => [...world(x, y), z]
const stage = ({ u, v = 0, eye, far, view, line, turn = 0, tilt = 0 }) => ({ look: onPage(u, v, eye), far, view, turn, tilt, lift: line + eye / far / tan(view * PI / 360) })
const moves = [
  { from: 4.9, to: 7.2, pose: follow },
  { from: 9.1, to: 11.9, pose: () => ({ look: [-1, 0, 0], far: 33, turn: 0, tilt: 42, view: 36 }) },
  { from: 11.9, to: 14.2, pose: t => ({ look: [26.4 + (t - 14.5) * 0.5, 0.4, 0], far: 78 - (t - 14.5) * 1.6, turn: 1 - (t - 14.5), tilt: 45, view: 36 }) },
  { from: 15, to: 17.3, pose: t => ({ look: [42.4, 1.7, 0], far: 37 - (t - 17), turn: -11 - (t - 17) * 1.5, tilt: 31, view: 36 }) },
  { from: 17.3, to: 19.9, pose: t => ({ look: [22 + (t - 18) * 0.8, 0, 3], far: 84, turn: 3, tilt: 5, view: 30 }) },
  { from: 21.5, to: 26.6, pose: () => ({ look: [39, 0, 3.6], far: 64, turn: -7, tilt: 7, view: 30 }) },
  { from: 26.6, to: 30.3, pose: t => ({ look: [55.5, -2, -9], far: 27 - (t - 31) * 0.35, turn: -38, tilt: 50, view: 58 }) },
  { from: 32.9, to: 37.2, pose: t => ({ look: on(-112, -10, 0), far: 15000, turn: -14, tilt: 40, view: 40 }) },
  { from: 36.2, to: 43.6, pose: t => ({ look: on(-8, 4, 2400), far: 11000, turn: 18 + (t - 40) * 1.6, tilt: 15, view: 46, iris: 0.0026 }) },
  { from: 44.2, to: 49.0, pose: t => ({ look: on(-1, -1, 0), far: 25800 - (t - 49) * 120, turn: 0, tilt: 66, view: 40 }) },
  { from: 51.7, to: 54.6, pose: t => ({ look: on(-13 - (t - 55) * 0.8, -29, 0), far: 5600, turn: 0, tilt: 47, view: 40 }) },
  { from: 58.7, to: 60.7, pose: t => ({ look: on(-54, -68, 0), far: 5400, turn: 0, tilt: 44, view: 40 }) },
  { from: 61.3, to: 64.1, pose: t => ({ look: on(-4, 0, 3980), far: 21300, turn: (t - 67.6) * 1.5, tilt: 11, view: 34 }) },
  { from: 69.6, to: 72.4, pose: t => ({ look: on(93 + (t - 73) * 2, -8, 1900), far: 11800, turn: (t - 73) * 1.6 - 7, tilt: 13, view: 34 }) },
  { from: 74.6, to: 77.4, pose: t => ({ look: on(76 + (t - 77) * 1.5, -92, 0), far: 7000, turn: -24, tilt: 25, view: 40 }) },
  { from: 79.6, to: 82.2, pose: t => ({ look: on(-20, -14, 0), far: 27000, turn: 0, tilt: 50, view: 40 }) },
  { from: 81.4, to: 84.6, pose: () => ({ look: onPage(80, 55), far: 16300, turn: 0, tilt: 75, view: 42 }) },
  { from: 84.6, to: 87.0, pose: t => stage({ u: 27 - (t - 87.9) * 4, eye: 900, far: 4600, view: 46, line: -0.28, turn: 36 }) },
  { from: 87.7, to: 90.3, pose: () => stage({ u: 80, eye: 2800, far: 10200, view: 46, line: -0.38 }) },
  { from: 90.0, to: 91.9, pose: () => stage({ u: 80, eye: 900, far: 10500, view: 46, line: -0.5 }) },
  { from: 92.0, to: 93.25, pose: () => stage({ u: 134, eye: -3000, far: 6200, view: 50, line: 0.56, turn: -24 }) },
  { from: 93.2, to: 94.45, pose: t => stage({ u: 80, eye: -450, far: 11000 + (t - 94.6) * 60, view: 46, line: 0.06 }) },
  { from: 95.0, to: 96.1, pose: t => stage({ u: 110 - (t - 96) * 0.5, eye: -400, far: 4900, view: 46, line: 0.3, turn: -20 }) },
  { from: 95.95, to: 97.6, pose: () => stage({ u: 87, eye: 2900, far: 6800, view: 46, line: 0.1, turn: -24 }) },
  { from: 98.2, to: 99.4, pose: t => stage({ u: 90, eye: 1300, far: 7000 + (t - 100) * 60, view: 46, line: 0.24, turn: -24 }) },
  { from: 101.4, to: 102.7, pose: () => stage({ u: 130, eye: -2800, far: 7300, view: 46, line: 0.72, turn: -24 }) },
  { from: 103.95, to: 105.7, pose: () => stage({ u: 50, eye: 1700, far: 7800, view: 46, line: -0.5, turn: -12 }) },
  { from: 107.6, to: 108.7, pose: () => stage({ u: 67, v: 50, eye: 1000, far: 4400, view: 46, line: -0.5, turn: 14 }) },
  { from: 108.65, to: 110.6, pose: () => stage({ u: 80, v: 50, eye: 1900, far: 6800, view: 46, line: -0.6, turn: -12 }) },
  { from: 111.05, to: 112.5, pose: t => stage({ u: 120, v: 46, eye: 3600, far: 6200, view: 46, line: -0.3, turn: (t - 114.2) * 3 }) },
  { from: 113.6, to: 114.9, pose: t => stage({ u: 124, v: 50, eye: 3700, far: 7600, view: 46, line: -0.48, turn: (t - 114.2) * 3 }) },
  { from: 116.0, to: 117.35, pose: () => ({ look: onPage(80, 55), far: 16300, turn: 0, tilt: 62, view: 42 }) },
  { from: 117.3, to: 119.1, pose: t => ({ look: onPage(46 + (t - 117.25) * 3, 74 - (t - 117.25) * 7), far: 7200, turn: -14, tilt: 30, view: 40 }) },
  { from: 119.4, to: 121.0, pose: () => ({ look: onPage(155, 44), far: 11600, turn: -28, tilt: 20, view: 42 }) },
  { from: 120.9, to: 123.4, pose: () => ({ look: onPage(81, 0, 1150), far: 19000, turn: 0, tilt: 0, view: 34 }) },
]

export const poseAt = t => moves.reduce((was, { from, to, pose }) => {
  const w = ease(t, from, to)
  if (!w) return was
  return w < 1 ? between(was, pose(t), w) : pose(t)
}, first(t))
