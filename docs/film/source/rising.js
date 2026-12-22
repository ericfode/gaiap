import { white } from './sheet.js'
import { blend, ease, min, mix } from './math.js'

export const thickEnough = ({ half }) => min(...half) > 1

export const fromPaper = ({ half }, tone, glow) => {
  const up = ease(half[2], 0, 60)
  return { tone: blend(white, tone, up), glow: mix(0.04, glow, up) }
}
