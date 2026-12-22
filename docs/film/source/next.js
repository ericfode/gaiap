import { faction } from './faction.js'
import { drawRail } from './rail.js'
import { onPage, page } from './sheet.js'
import { track } from './track.js'
import { unit } from './map.js'
import { lamp, night } from './tone.js'
import { blend, ease, pulse, scale, span } from './math.js'

const { room } = faction.plan
const run = { from: 120.2, to: 121.4 }
const [edge] = page
const goal = [206, 68], ring = 3.4 * unit
const path = track([[edge, 40], [178, 40], [goal[0] - 3, goal[1] - 3]].map(([u, v]) => onPage(u, v).slice(0, 2)), 5 * unit)
const spot = (side, lift = 0) => s => {
  const { x, y, dx, dy } = path.at(s)
  return [x - dy * side, y + dx * side, lift]
}
const gone = t => 1 - ease(t, 121.9, 122.6)
const reached = t => path.long * ease(t, run.from, run.to)
const lit = t => ease(t, run.to - 0.03, run.to + 0.12)

const places = room.map(({ name }) => name).join(', ')
const drawPlaces = (t, brush, camera) => brush.label(camera, places, onPage(...goal), {
  size: 62, dy: 58, align: 0.5, face: 'bold', tone: night.ink, fade: span(t, 120.6, 122.2, 0.35, 0.35),
})

export const drawNext = (t, brush, camera) => {
  const fade = gone(t), far = reached(t), on = lit(t), born = ease(t, run.from + 0.2, run.from + 0.7)
  for (const side of [-0.85, 0.85]) if (far > 1) drawRail(brush, spot(side * unit), 0, far, { half: 0.2 * unit, tone: night.ink, fade })
  if (!born) return
  const flash = 1 + 1.2 * pulse(t, run.to, 0.05, 0.9), rim = { corner: 1e6, stroke: 0.7 * unit, line: night.ink, edge: born * fade }
  if (on) brush.pool(onPage(...goal, 2), 44 * unit, lamp, 4.5 * flash * on * fade, 4.5 * unit, 2 * unit)
  brush.plate(onPage(...goal, 4), [ring, 0, 0], [0, ring, 0], { ...rim, fill: blend(night.ground, scale(lamp, 2 * flash), on), fade: born * fade })
  drawPlaces(t, brush, camera)
}

export const lightNext = (a, b, brush) => {
  const p = spot(0, 70)(reached(a)), q = spot(0, 70)(reached(b))
  if (a < run.to) brush.spark(...p, ...q, lamp, 12, 110)
}
