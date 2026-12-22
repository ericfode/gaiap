import { drawRail } from './rail.js'
import { onPage } from './sheet.js'
import { track } from './track.js'
import { add, clamp, min } from './math.js'

export const upright = ([a, low], [b, high], level, { v, bow = 700 }) => {
  const [left, y] = onPage(a, v), [right] = onPage(b, v)
  const path = track([[left, low], [left, level], [right, level], [right, high]], bow)
  const at = s => {
    const { x, y: z } = path.at(s)
    return [x, y, z]
  }
  return { long: path.long, at, end: at(path.long), down: high < level ? -1 : 1 }
}

const thin = 26, tip = 230, wide = 105
const flat = [0, 1, 0], none = [0, 0, 0]
export const drawUpright = (brush, { long, at, end, down }, from, to, tone, fade) => {
  const neck = long - tip, last = min(to, neck), grown = clamp((to - neck) / tip), color = [...tone, fade]
  const base = add(end, [0, 0, -down * tip])
  if (last > from) drawRail(brush, at, from, last, { half: thin, up: flat, tone, fade })
  if (grown) brush.ribbon(base, add(base, [0, 0, down * tip * grown]), [grown, 0, 0], none, color, color, { half: wide })
}
