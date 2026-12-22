import { kept } from './kept.js'
import { abs, floor, round } from './math.js'

const wide = 32, high = 18, near = 20

export const times = [12, 60.5, 82, 101]

export const glance = (film, t, samples) => {
  const { width, height } = film.size, cells = new Float64Array(wide * high)
  film.draw(t, { samples, most: samples })
  const seen = film.pixels(new Uint8Array(width * height * 4))
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    const i = (y * width + x) * 4
    cells[floor(y * high / height) * wide + floor(x * wide / width)] += 0.2126 * seen[i] + 0.7152 * seen[i + 1] + 0.0722 * seen[i + 2]
  }
  return cells.map(light => round(light * wide * high / width / height))
}

const far = (text, cells) => {
  const then = atob(text)
  return cells.reduce((most, light, i) => Math.max(most, abs(light - then.charCodeAt(i))), 0)
}

export const strayed = (film, samples = 4) => kept.map(([t, text]) => [t, far(text, glance(film, t, samples))])

export const alike = film => strayed(film).every(([, by]) => by < near)
