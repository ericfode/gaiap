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
const home = more => stage({ u: 80, eye: 2400, far: 11100, view: 46, line: -0.04, ...more })
const moves = [
  { from: 4.9, to: 7.2, pose: follow },
  { from: 9.1, to: 11.9, pose: () => ({ look: [-1, 0, 0], far: 33, turn: 0, tilt: 42, view: 36 }) },
  { from: 11.9, to: 14.2, pose: t => ({ look: [26.4 + (t - 14.5) * 0.5, 0.4, 0], far: 78 - (t - 14.5) * 1.6, turn: 1 - (t - 14.5), tilt: 45, view: 36 }) },
  { from: 15, to: 17.3, pose: t => ({ look: [42.4, 1.7, 0], far: 37 - (t - 17), turn: -11 - (t - 17) * 1.5, tilt: 31, view: 36 }) },
  { from: 17.3, to: 19.9, pose: t => ({ look: [22 + (t - 18) * 0.8, 0, 3], far: 84, turn: 3, tilt: 5, view: 30 }) },
  { from: 21.5, to: 26.6, pose: () => ({ look: [39, 0, 3.6], far: 64, turn: -7, tilt: 7, view: 30 }) },
  { from: 26.6, to: 30.3, pose: t => ({ look: [55, -2, -6], far: 32 - (t - 31) * 0.35, turn: -36, tilt: 44, view: 62 }) },
  { from: 32.9, to: 37.2, pose: t => ({ look: on(-112, -10, 0), far: 15000, turn: -14, tilt: 40, view: 40 }) },
  { from: 36.2, to: 43.6, pose: t => ({ look: on(-8, 4, 2400), far: 11000, turn: 18 + (t - 40) * 1.6, tilt: 15, view: 46, iris: 0.0026 }) },
  { from: 44.2, to: 49.0, pose: t => ({ look: on(-1, -1, 0), far: 25800 - (t - 49) * 120, turn: 0, tilt: 66, view: 40 }) },
  { from: 52.2, to: 54.7, pose: t => ({ look: on(-13 - (t - 55) * 0.8, -29, 0), far: 5600, turn: 0, tilt: 47, view: 40 }) },
  { from: 58.7, to: 60.7, pose: t => ({ look: on(-54, -68, 0), far: 5400, turn: 0, tilt: 44, view: 40 }) },
  { from: 61.3, to: 64.1, pose: t => ({ look: on(-4, 0, 3980), far: 21300, turn: (t - 67.6) * 1.5, tilt: 11, view: 34 }) },
  { from: 69.6, to: 72.2, pose: t => ({ look: on(63.5 + (t - 73) * 0.4, -8, 2300), far: 15300, turn: 9 - (t - 73) * 0.6, tilt: 13, view: 34 }) },
  { from: 74.6, to: 77.4, pose: t => ({ look: on(84 + (t - 77) * 0.8, -90, 0), far: 8900, turn: -21, tilt: 25, view: 40 }) },
  { from: 80.1, to: 82.2, pose: t => ({ look: on(-20, -14, 0), far: 27000, turn: 0, tilt: 50, view: 40 }) },
  { from: 81.4, to: 84.6, pose: () => ({ look: onPage(80, 55), far: 16300, turn: 0, tilt: 75, view: 42 }) },
  { from: 84.6, to: 87.9, pose: () => home({ line: -0.07 }) },
  { from: 92.1, to: 93.5, pose: () => home() },
  { from: 95.2, to: 96.5, pose: () => stage({ u: 62.5, eye: 1300, far: 8900, view: 46, line: -0.18 }) },
  { from: 101.05, to: 102.25, pose: () => home() },
  { from: 108.25, to: 109.9, pose: () => home({ far: 9000, line: -0.46 }) },
  { from: 112.0, to: 113.1, pose: () => stage({ u: 69, v: 54, eye: 6000, far: 8300, view: 46, line: -0.24 }) },
  { from: 113.8, to: 115.1, pose: () => stage({ u: 84, v: 54, eye: 6200, far: 9600, view: 46, line: -0.27 }) },
  { from: 116.5, to: 117.4, pose: () => ({ look: onPage(80, 55), far: 16300, turn: 0, tilt: 62, view: 42 }) },
  { from: 117.3, to: 119.1, pose: t => ({ look: onPage(46 + (t - 117.25) * 3, 74 - (t - 117.25) * 7), far: 7200, turn: -14, tilt: 30, view: 40 }) },
  { from: 119.6, to: 121.15, pose: () => ({ look: onPage(162, 48), far: 12600, turn: -26, tilt: 22, view: 42 }) },
  { from: 121.4, to: 123.4, pose: () => ({ look: onPage(86, 0, 550), far: 19000, turn: 0, tilt: 0, view: 34 }) },
]

export const poseAt = t => moves.reduce((was, { from, to, pose }) => {
  const w = ease(t, from, to)
  if (!w) return was
  return w < 1 ? between(was, pose(t), w) : pose(t)
}, first(t))
