import { unit, world } from './map.js'
import { day, night } from './tone.js'
import { atan2, cos, ease, max, PI, scale, sin } from './math.js'

const size = [320, 226]
export const page = [size[0] / 2, size[1] / 2]
const [left, bottom] = world(-page[0], -page[1])
const [cx, cy] = world(0, 0)
const [wide, tall] = page.map(x => x * unit)
export const hinge = cx
const under = -40

export const folds = [[81.0, 82.15], [82.2, 83.35]]
const angle = (t, k) => PI * ease(t, ...folds[k])
export const swing = (from, to) => max(...folds.map((_, k) => angle(to, k) - angle(from, k)))

export const turned = (t, eye) => angle(t, 0) > atan2(eye[2], eye[0] - cx)

const still = p => p
export const bend = t => {
  const a = angle(t, 0)
  if (!a) return still
  const c = cos(a), s = sin(a), sunk = 4 * under * a / PI
  return ([x, y, z]) => x <= cx ? [x, y, z + sunk] : [cx + (x - cx) * c - z * s, y, (x - cx) * s + z * c + sunk]
}

export const onPage = (u, v, lift = 0) => [left + u * unit, bottom + v * unit, lift]

const raised = t => PI - angle(t, 1)

export const faced = (t, eye) => (eye[1] - cy) * sin(raised(t)) + eye[2] * cos(raised(t)) > 0

export const turnPage = t => {
  if (t > folds[1][1]) return still
  const c = cos(raised(t)), s = sin(raised(t))
  return ([x, y, z]) => {
    const r = cy - y
    return [x, cy - r * c + z * s, r * s + z * c]
  }
}

export const facing = (t, eye) => faced(t, eye) ? 0 : max(0, sin(angle(t, 0) - atan2(eye[2], eye[0] - cx)))

export const backwards = t => {
  const over = bend(t), turn = turnPage(t), z = under * (1 + 3 * angle(t, 0) / PI)
  return ([x, y]) => {
    const [u, v, w] = over([x, y, z])
    return v > cy ? turn([u, 2 * cy - v, -w]) : [u, v, w]
  }
}

const map = scale(night.ground, 0.8)
export const white = scale(day.zone, 0.96)
const leaf = ([a, b, c], tone, fade = 1) => ({
  at: b.map((x, i) => (x + c[i]) / 2), right: b.map((x, i) => (x - a[i]) / 2), up: c.map((x, i) => (x - a[i]) / 2), tone, fade, lit: tone === white,
})

const area = (x, y, w, h, z) => [[x, y, z], [x + w, y, z], [x, y + h, z]]

export const inset = { u: 97, v: 50.8, wide: 54.1, tall: 38.2 }
export const small = inset.wide / size[0]
const [mx, my] = onPage(inset.u + inset.wide / 2, inset.v + inset.tall / 2)
export const shrink = ([x, y, z]) => [mx + (x - cx) * small, my + (y - cy) * small, z * small]

const around = ({ u, v, wide, tall }, turn) => [
  [0, 0, page[0], v], [0, v + tall, page[0], page[1] - v - tall], [0, v, u, tall], [u + wide, v, page[0] - u - wide, tall],
].map(([a, b, w, h]) => leaf(area(...onPage(a, b).slice(0, 2), w * unit, h * unit, 0).map(turn), white))

const gap = leaf(area(...onPage(inset.u, inset.v).slice(0, 2), inset.wide * unit, inset.tall * unit, 0), white)
export const filled = fade => fade ? [{ ...gap, fade }] : []

export const covered = t => ease(t, 75.4, 77.4)

export const leaves = (t, eye) => {
  const seen = covered(t), a = angle(t, 0)
  if (!seen) return []
  if (t > folds[1][1]) return around(inset, still)
  if (a < PI) {
    const half = (from, z) => area(from, bottom, wide, tall * 2, z).map(bend(t))
    return [leaf(half(left, under), map, seen), leaf(half(cx + 1, under * (1 + 3 * a / PI)), turned(t, eye) ? white : map, seen)]
  }
  return [leaf(area(left, bottom, wide, tall, -1), white), ...faced(t, eye) ? around(inset, turnPage(t)) : [flap(t)]]
}

const flap = t => leaf([[left, cy, 0], [cx, cy, 0], [left, bottom, 0]].map(turnPage(t)), white)

export const shade = t => t > folds[0][1] && t < folds[1][1] ? flap(t) : null
