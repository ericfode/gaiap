import { ceil, cross, min, range, sub, unit } from './math.js'

const pieces = (from, to, step) => range(ceil((to - from) / step)).map(i => [from + i * step, min(from + (i + 1) * step, to)])

export const drawRail = (brush, spot, from, to, { step = 150, up = [0, 0, 1], tone, fade = 1, ...look }) => {
  const color = [...tone, fade], aside = s => unit(cross(sub(spot(s + 1), spot(s - 1)), up))
  for (const [a, b] of pieces(from, to, step)) brush.ribbon(spot(a), spot(b), aside(a), aside(b), color, color, { start: a, end: b, ...look })
}
