import { place } from './camera.js'
import { poseAt } from './path.js'
import { slide } from './station.js'
import { stirred } from './row.js'
import { swing } from './sheet.js'
import { abs, ceil, clamp, hypot, max, min, PI, sub, tan, unit } from './math.js'

const nearest = (t, z, far) => min(far, t > 84.6 && t < 123 ? max(3 * abs(z), far / 2) : 3 * abs(z))
const drift = (a, b, t) => {
  const from = place(a), to = place(b)
  return hypot(...sub(to, from)) / nearest(t, from[2], a.far) + hypot(...sub(unit(sub(b.look, to)), unit(sub(a.look, from))))
}

const stirs = (t, to) => to > 87.8 && t < 108.5 ? stirred(t, to) : 0

const moved = (t, open) => {
  const pose = poseAt(t), to = t + open
  return max(drift(pose, poseAt(to), t), swing(t, to), (slide(t, to) + stirs(t, to)) / pose.far) * 540 / tan(pose.view * PI / 360)
}

export const pace = (t, open) => clamp(ceil(moved(t, open) / 24), 1, 5)
