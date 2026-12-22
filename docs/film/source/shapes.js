const none = [0, 0, 0]

export const makeShapes = (put, eye, claim) => {
  const off = at => [at[0] - eye[0], at[1] - eye[1], at[2] - eye[2]]
  return {
    spark(ax, ay, az, bx, by, bz, tone, gain, radius, thread = 0) {
      const { data, at } = claim('spark')
      data[at] = ax - eye[0]
      data[at + 1] = ay - eye[1]
      data[at + 2] = az - eye[2]
      data[at + 3] = bx - eye[0]
      data[at + 4] = by - eye[1]
      data[at + 5] = bz - eye[2]
      data[at + 6] = tone[0] * gain
      data[at + 7] = tone[1] * gain
      data[at + 8] = tone[2] * gain
      data[at + 9] = radius
      data[at + 10] = thread
    },
    plate: (at, right, up, { corner = 0, stroke = 0, dash = 0, gap = 0.5, fill, fade = 0, line, edge = 0 }) =>
      put('plate', ...off(at), ...right, ...up, corner, stroke, dash, gap, ...(fill ?? none), fill ? fade : 0, ...(line ?? none), line ? edge : 0),
    glyph: (at, right, up, box, tone, fade) => put('glyph', ...off(at), ...right, ...up, ...box, ...tone, fade),
    solid: (at, size, { turn = 0, corner = 0, bevel = 0.05, axis = 0, tone, shine = 0, glow = none }) =>
      put('solid', ...off(at), ...size, turn, corner, bevel, axis, ...tone, shine, ...glow),
    paper: (at, right, up, tone, fade) => put('paper', ...off(at), ...right, ...up, ...tone, fade),
    shine: (at, right, up, fade) => put('shine', ...off(at), ...right, ...up, ...none, fade),
    ribbon: (from, to, side, other, first, last, { half, start = 0, end = 0, dash = 0, gap = 0.5, trace = -1 }) =>
      put('ribbon', ...off(from), ...off(to), ...side, ...other, ...first, ...last, half, start, end, dash, trace, gap),
    stack: ([x, y], [cx, cy, cz, nx, ny, nz], size, wide, tone, gain, way = 1) => {
      const at = [x + (cx + nx / 2 - wide / 2) * size, y + (cy + ny / 2 - wide / 2) * size, (cz + nz / 2) * size * way]
      put('stack', ...off(at), nx * size / 2, ny * size / 2, nz * size / 2 * way, ...tone, gain, nx, ny, nz, cx, cy, cz)
    },
    grains: (at, size, { grain, first = [0, 0, 0], tone, glow = 0 }) =>
      put('grains', ...off(at), ...size, ...tone, glow, ...size.map(x => x * 2 / grain), ...first),
    pool: (at, radius, tone, gain, height, grid, dots = 1) =>
      put('pool', ...off(at), tone[0] * gain, tone[1] * gain, tone[2] * gain, radius, height, grid, dots),
  }
}
