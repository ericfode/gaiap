import { makePainter } from './painter.js'
import { makeType } from './type.js'
import { makeWriter } from './writing.js'
import { lens } from './camera.js'
import { length } from './clock.js'
import { abs, cos, floor, range, round, sin, sqrt } from './math.js'
import { black } from './tone.js'
import { poseAt } from './path.js'
import { scenes } from './scenes.js'
import { moodAt } from './mood.js'
import { pace } from './pace.js'

const shutter = 1 / 60
const halton = (i, base) => {
  let f = 1, r = 0
  for (let n = i; n > 0; n = floor(n / base)) {
    f /= base
    r += f * (n % base)
  }
  return r
}

const jitters = n => range(n).map(i => [halton(i + 1, 2) - 0.5, halton(i + 1, 3) - 0.5])

const disc = (i, n) => {
  const r = sqrt((i + 0.5) / n), a = i * 2.399963
  return [r * cos(a), r * sin(a)]
}

export const openFilm = async (canvas, { width = 1920, height = 1080 } = {}) => {
  const type = await makeType(new URL('../../atlas/fonts/overpass.woff2', import.meta.url))
  const painter = makePainter(canvas, type.canvas, width, height)
  const writer = makeWriter(type, painter)
  const brush = { ...painter, ...writer }

  const see = (t, i, n) => {
    const pose = poseAt(t), reach = (pose.iris ?? 0) * pose.far
    return lens(pose, { width, height, jitter: n > 1 ? jitters(n)[i] : [0, 0], shift: n > 1 ? disc(i, n).map(x => x * reach) : [0, 0] })
  }
  const show = (t, part, ...rest) => scenes.forEach(scene => scene[part] && t >= scene.from && t < scene.to && scene[part](t, ...rest))

  const draw = (t, { samples: few = 1, open = shutter } = {}) => {
    const mood = moodAt(t), samples = few * pace(t, open)
    const moments = range(samples).map(i => (i + samples % 2 / 2) / samples).sort((a, b) => abs(b - 0.5) - abs(a - 0.5))
    let camera
    painter.start()
    for (const part of moments) {
      const now = t + part * open
      const mood = moodAt(now)
      camera = see(now, floor(part * samples), samples)
      painter.view(camera, mood, mood.back)
      show(now, 'draw', brush, camera)
      painter.collect(1 / samples)
    }
    const from = see(t, 0, 1)
    painter.view(from, mood, black, { to: see(t + open, 0, 1), middle: camera })
    show(t, 'lights', t + open, brush, from)
    painter.collect(1)
    painter.finish(mood.haze, round(t / shutter) + 1)
  }

  return { draw, pixels: painter.pixels, width, height }
}

const play = async () => {
  const film = await openFilm(document.querySelector('canvas'))
  const began = performance.now()
  const step = () => {
    film.draw(location.hash ? Number(location.hash.slice(1)) : (performance.now() - began) / 1000 % length)
    requestAnimationFrame(step)
  }
  step()
}

if (!navigator.webdriver) play()
