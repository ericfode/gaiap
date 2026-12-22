export const { abs, acos, min, max, floor, ceil, round, sin, cos, tan, sqrt, hypot, exp, log, pow, PI, atan2, sign } = Math

export const clamp = (x, low = 0, high = 1) => min(high, max(low, x))
export const mix = (a, b, w) => a + (b - a) * w
export const ramp = (t, from, to) => clamp((t - from) / (to - from))
export const smooth = x => x * x * x * (x * (x * 6 - 15) + 10)
export const ease = (t, from, to) => smooth(ramp(t, from, to))
export const pulse = (t, at, rise, fall) => t < at ? ease(t, at - rise, at) : 1 - ease(t, at, at + fall)
export const span = (t, from, to, rise, fall) => ease(t, from, from + rise) * (1 - ease(t, to - fall, to))
export const range = (n, from = 0) => Array.from({ length: n }, (_, i) => i + from)
export const sum = (items, pick = x => x) => items.reduce((all, item) => all + pick(item), 0)

export const chance = (i, k = 0) => {
  let h = Math.imul(i + 1, 0x9e3779b1) ^ Math.imul(k + 1, 0x85ebca6b)
  h = Math.imul(h ^ h >>> 15, 0x2c1b3c6d)
  h = Math.imul(h ^ h >>> 12, 0x297a2d39)
  return ((h ^ h >>> 15) >>> 0) / 4294967296
}

export const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
export const scale = (a, k) => [a[0] * k, a[1] * k, a[2] * k]
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
export const unit = a => scale(a, 1 / (hypot(...a) || 1))
export const blend = (a, b, w) => a.map((x, i) => mix(x, b[i], w))
