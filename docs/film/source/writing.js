import { add, scale } from './math.js'

export const painted = { align: 0.5, face: 'heavy', even: true, tone: [0.006, 0.007, 0.009] }

export const makeWriter = (type, painter) => {
  const write = (text, at, { size, right, up, align = 0, face = 'bold', even = false, tone, fade = 1 }) => {
    if (fade <= 0.002) return
    const { spots, width } = type.line(text, face, even)
    const low = type.rise - type.tall
    for (const { box, room, x } of spots) {
      const corner = add(at, add(scale(right, (x - width * align) * size), scale(up, low * size)))
      painter.glyph(corner, scale(right, room * size), scale(up, type.tall * size), box, tone, fade)
    }
  }
  return {
    write,
    eye: (at, { size, right, up, tone, fade = 1 }) =>
      painter.glyph(add(at, add(scale(right, -size / 2), scale(up, -size / 2))), scale(right, size), scale(up, size), type.eye, tone, fade),
    width: (text, face, even) => type.line(text, face, even).width,
    label(camera, text, at, { size, dx = 0, dy = 0, ...look }) {
      const depth = (at[0] - camera.eye[0]) * camera.ahead[0] + (at[1] - camera.eye[1]) * camera.ahead[1] + (at[2] - camera.eye[2]) * camera.ahead[2]
      if (depth <= camera.near) return
      const pixel = depth / camera.focal
      const spot = add(at, add(scale(camera.right, dx * pixel), scale(camera.up, dy * pixel)))
      write(text, spot, { size: size * pixel, right: camera.right, up: camera.up, ...look })
    },
  }
}
