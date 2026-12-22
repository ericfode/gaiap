const none = [0, 0, 0]

export const makeShapes = (put, eye) => {
  const off = at => [at[0] - eye[0], at[1] - eye[1], at[2] - eye[2]]
  return {
    spark: (ax, ay, az, bx, by, bz, tone, gain, radius, thread = 0) =>
      put('spark', ax - eye[0], ay - eye[1], az - eye[2], bx - eye[0], by - eye[1], bz - eye[2], tone[0] * gain, tone[1] * gain, tone[2] * gain, radius, thread),
    plate: (at, right, up, { corner = 0, stroke = 0, dash = 0, gap = 0.5, fill, fade = 0, line, edge = 0 }) =>
      put('plate', ...off(at), ...right, ...up, corner, stroke, dash, gap, ...(fill ?? none), fill ? fade : 0, ...(line ?? none), line ? edge : 0),
    glyph: (at, right, up, box, tone, fade) => put('glyph', ...off(at), ...right, ...up, ...box, ...tone, fade),
    solid: (at, size, { turn = 0, corner = 0, bevel = 0.05, axis = 0, tone, shine = 0, glow = none }) =>
      put('solid', ...off(at), ...size, turn, corner, bevel, axis, ...tone, shine, ...glow),
    paper: (at, right, up, tone, fade) => put('paper', ...off(at), ...right, ...up, ...tone, fade),
    shine: (at, right, up, fade) => put('shine', ...off(at), ...right, ...up, ...none, fade),
    house: (at, size, { tone, line = 0, columns = 1, deep = 1, rows = 1, seed = 0, lit = 0, gain = 0, edge = 0 }) =>
      put('house', ...off(at), ...size, ...tone, line, columns, deep, rows, seed, lit, gain, edge, 0),
    tube: (from, to, ahead, after, radius, tone, { start = 0, end = 0, dash = 0, gap = 0.5 }) =>
      put('tube', ...off(from), ...off(to), ...ahead, ...after, ...tone, radius, start, end, dash, gap),
    ribbon: (from, to, side, other, first, last, { half, start = 0, end = 0, dash = 0, gap = 0.5, trace = -1 }) =>
      put('ribbon', ...off(from), ...off(to), ...side, ...other, ...first, ...last, half, start, end, dash, trace, gap),
    stack: ([x, y], [cx, cy, cz, nx, ny, nz], size, wide, tone, gain, way = 1) => {
      const at = [x + (cx + nx / 2 - wide / 2) * size, y + (cy + ny / 2 - wide / 2) * size, (cz + nz / 2) * size * way]
      put('stack', ...off(at), nx * size / 2, ny * size / 2, nz * size / 2 * way, ...tone, gain, nx, ny, nz, cx, cy, cz)
    },
    pool: (at, radius, tone, gain, height, grid, dots = 1) =>
      put('pool', ...off(at), tone[0] * gain, tone[1] * gain, tone[2] * gain, radius, height, grid, dots),
  }
}
