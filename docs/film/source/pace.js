import { place } from './camera.js'
import { poseAt } from './path.js'
import { rush } from './beats.js'
import { slide } from './station.js'
import { swing } from './sheet.js'
import { abs, ceil, clamp, hypot, max, min, PI, sub, tan, unit } from './math.js'

const drift = (a, b) => {
  const from = place(a), to = place(b)
  return hypot(...sub(to, from)) / min(a.far, 3 * abs(from[2])) + hypot(...sub(unit(sub(b.look, to)), unit(sub(a.look, from))))
}

const moved = (t, open) => {
  const pose = poseAt(t), to = t + open
  return max(drift(pose, poseAt(to)), swing(t, to), rush(t, to) / pose.far, slide(t, to) / pose.far) * 540 / tan(pose.view * PI / 360)
}

export const pace = (t, open) => clamp(ceil(moved(t, open) / 24), 1, 5)
