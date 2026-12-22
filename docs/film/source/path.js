import { between } from './camera.js'
import { atan2, clamp, ease, mix, PI, range, sin, sum } from './math.js'
import { ride, trunk } from './station.js'
import { world } from './map.js'
import { onPage } from './sheet.js'
import { inTown } from './town.js'
import { apart } from './twins.js'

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
  { from: 84.1, to: 86.6, pose: t => ({ look: onPage(52, 37.6), far: 6700 - (t - 87) * 60, turn: 0, tilt: 76, view: 42 }) },
  { from: 87.7, to: 90.3, pose: () => ({ look: inTown(0, -260, 60), far: 1500, turn: 0, tilt: 22, view: 44 }) },
  { from: 89.3, to: 91.3, pose: t => ({ look: inTown(32, 176 + (t - 91) * 7, 22), far: 530, turn: 0, tilt: -0.8, view: 57, lift: -0.52, slide: -0.04 }) },
  { from: 94.3, to: 95.75, pose: () => ({ look: inTown(0, -70, 0), far: 170, turn: 0, tilt: 58, view: 56 }) },
  { from: 95.1, to: 97.0, pose: t => ({ look: inTown(0, 330 + (t - 97) * 20, -330), far: 460, turn: 0, tilt: 13, view: 58 }) },
  { from: 98.2, to: 101.3, pose: t => ({ look: inTown(apart(t) / 2 + 24, 0, -12), far: 1980, turn: 0, tilt: 9, view: 27 }) },
  { from: 107.4, to: 110.4, pose: () => ({ look: onPage(80, 55), far: 16300, turn: 0, tilt: 75, view: 42 }) },
  { from: 110.3, to: 113.2, pose: t => ({ look: onPage(54, 54.5), far: 9900 - (t - 112) * 90, turn: 0, tilt: 75, view: 42 }) },
  { from: 114.4, to: 117, pose: t => ({ look: onPage(46 + (t - 116) * 3, 74 - (t - 116) * 7), far: 7200, turn: -14, tilt: 30, view: 40 }) },
  { from: 118, to: 120.6, pose: t => ({ look: onPage(147, 8, 200), far: 5200, turn: -34, tilt: 17, view: 40 }) },
  { from: 120.7, to: 123.4, pose: () => ({ look: onPage(81, 0, 1150), far: 19000, turn: 0, tilt: 0, view: 34 }) },
]

export const poseAt = t => moves.reduce((was, { from, to, pose }) => {
  const w = ease(t, from, to)
  if (!w) return was
  return w < 1 ? between(was, pose(t), w) : pose(t)
}, first(t))
