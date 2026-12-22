import { faction } from './faction.js'
import { amount } from './ledger.js'
import { poseAt } from './path.js'
import { counted } from './plan.js'
import { closing, done, week } from './row.js'
import { night } from './tone.js'
import { abs, add, blend, ease, floor, round, scale, span, sum } from './math.js'

export const held = t => floor(t * 60 + 0.001) / 60
export const whole = centi => amount(round(abs(centi) / 100) * 100, 0)
export const totalAt = t => done([...week, ...closing], t) + sum(faction.plan.room, ({ name }) => counted(name, t))

const right = 880, base = 292
const turns = 104.1, gone = 108.2
export const drawTotal = (t, brush, camera) => {
  const fade = span(t, 89.1, gone, 0.3, 0.2), spot = add(camera.eye, scale(camera.ahead, camera.near * 4))
  const tone = blend(night.ink, night.soft, ease(t, turns, turns + 0.5)), down = poseAt(t).lift * 540
  const put = (text, up, look) => brush.label(camera, text, spot, { dx: right, dy: up - down, align: 1, tone, ...look })
  put(whole(totalAt(held(t))), base, { size: 176, face: 'heavy', even: true, fade })
  put('Earned this week', base + 168, { size: 60, fade: fade * (1 - ease(t, turns, turns + 0.2)) })
  put('Projected', base + 168, { size: 60, fade: fade * ease(t, turns + 0.15, turns + 0.4) })
}
