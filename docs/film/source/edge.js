import { onPage, page } from './sheet.js'
import { night } from './tone.js'
import { abs, ease, exp, min, mix, pow, ramp, range, scale } from './math.js'

const [wide] = page, pieces = 80
const headAt = t => mix(-10, 150, pow(1 - ramp(t, 86.5, 88.58), 1.7))
const burns = t => ease(t, 86.4, 86.8) * (1 - ease(t, 87.85, 88.15))

const toneAt = (u, t) => {
  const head = headAt(t), burn = burns(t) * exp(-abs(u - head) / (u > head ? 9 : 1.5))
  return [...scale(night.ink, 1 + 9 * burn), (u > head ? 0.9 : min(1, 3 * burn)) * (1 - ease(t, 107.4, 108.4))]
}

const up = [0, 0, 1]
export const drawEdge = (t, brush) => range(pieces).forEach(i => {
  const [a, b] = [i, i + 1].map(k => k * wide / pieces)
  brush.ribbon(onPage(a, -0.03), onPage(b, -0.03), up, up, toneAt(a, t), toneAt(b, t), { half: 13 })
})

const high = 400
export const flares = t => burns(t) ? [{ at: onPage(headAt(t), 3, high), tone: scale(night.ink, 1.6 * burns(t) * high * high) }] : []
