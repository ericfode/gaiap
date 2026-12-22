import { scale } from './math.js'

export const drawGlass = (brush, [x, y, z], [w, d, h], tone, fade, { stroke = 30, fill = 0.2 } = {}) => {
  const look = { stroke, line: scale(tone, 1.5), edge: fade, fill: tone, fade: fill * fade }
  brush.plate([x, y - d, z], [w, 0, 0], [0, 0, h], look)
  brush.plate([x - w, y, z], [0, d, 0], [0, 0, h], look)
  brush.plate([x + w, y, z], [0, d, 0], [0, 0, h], look)
  brush.plate([x, y, z + h], [w, 0, 0], [0, d, 0], look)
}
