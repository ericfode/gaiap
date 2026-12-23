import { abs, add, cos, cross, exp, log, mix, PI, scale, sin, tan, unit } from './math.js'

const up = [0, 0, 1]

export const place = ({ look, far, turn = 0, tilt }) => {
  const a = turn * PI / 180, b = tilt * PI / 180
  return add(look, scale([-sin(a) * cos(b), -cos(a) * cos(b), sin(b)], far))
}

export const between = (a, b, w) => {
  const far = exp(mix(log(a.far), log(b.far), w))
  const near = abs(b.far - a.far) < 1e-3 * a.far
  const run = near ? w : (far - a.far) / (b.far - a.far)
  const pose = { far, look: a.look.map((x, i) => mix(x, b.look[i], run)) }
  for (const name of ['turn', 'tilt', 'view', 'slide', 'lift', 'iris', 'roll']) pose[name] = mix(a[name] ?? 0, b[name] ?? 0, w)
  return pose
}

export const lens = (pose, { width, height, jitter = [0, 0], shift = [0, 0] }) => {
  const a = pose.turn * PI / 180, b = pose.tilt * PI / 180, r = (pose.roll ?? 0) * PI / 180
  const ahead = [sin(a) * cos(b), cos(a) * cos(b), -sin(b)]
  const flat = unit(cross(ahead, up)), steep = cross(flat, ahead)
  const right = add(scale(flat, cos(r)), scale(steep, sin(r)))
  const top = add(scale(steep, cos(r)), scale(flat, -sin(r)))
  const open = 1 / tan(pose.view * PI / 360)
  const focus = pose.far
  const eye = add(place(pose), add(scale(right, shift[0]), scale(top, shift[1])))
  const kx = open * height / width, ky = open
  const sx = (pose.slide ?? 0) + jitter[0] * 2 / width + shift[0] / focus * kx
  const sy = (pose.lift ?? 0) + jitter[1] * 2 / height + shift[1] / focus * ky
  const near = pose.near ?? pose.far * 0.02, far = pose.far * 60
  const k = (far + near) / (far - near), z = -2 * far * near / (far - near)
  const rows = [0, 1, 2].map(i => [right[i] * kx + ahead[i] * sx, top[i] * ky + ahead[i] * sy, ahead[i] * k, ahead[i]])
  return { eye, right, up: top, ahead, focal: open * 540, focus, iris: (pose.iris ?? 0) * focus, near, view: new Float32Array([...rows.flat(), 0, 0, z, 0]) }
}
