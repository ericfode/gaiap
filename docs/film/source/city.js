import { faction } from './faction.js'
import { around, inTown, landmarks, others, yard } from './town.js'
import { night } from './tone.js'
import { says } from './clock.js'
import { abs, chance, ease, floor, hypot, min, mix, pulse, range, scale } from './math.js'

const alone = [97.3, 98.5]
const back = [107.8, 108.7]
const flat = [108.7, 110]
const stand = t => ease(t, 88.9, 90.4) * (1 - ease(t, ...flat))
export const crowded = t => 1 - ease(t, ...alone) + ease(t, ...back)

const { trades, pilots, wrecks } = faction.seen
const facts = [
  { ...landmarks.exchange, count: trades, from: says('public', 1), long: 1.1, tone: night.trade, gain: 5, text: `${trades} trades` },
  { ...landmarks.roster, count: pilots, from: says('public', 2), long: 0.75, tone: night.ink, gain: 2.2, text: `${pilots} pilots` },
  { ...landmarks.arena, count: wrecks, from: says('public', 3), long: 0.3, tone: night.short, gain: 6, text: `${wrecks} ships lost` },
]

const shuffled = (n, k) => range(n).sort((a, b) => chance(a, k) - chance(b, k))
const panes = facts.flatMap(({ at, half, high, columns, rows, count, from, long, tone, gain }, k) => {
  const w = half[0] * 2 / columns, h = (high - 8) / rows
  return shuffled(columns * rows, 60 + k).slice(0, count).map((cell, i) => ({
    x: at[0] - half[0] + (cell % columns + 0.5) * w, y: at[1] - half[1] - 0.4, z: 4 + (floor(cell / columns) + 0.5) * h,
    w: w * 0.29, h: h * 0.31, tone, gain: gain * (0.55 + 0.75 * chance(i, 70 + k)), at: from + (i / count) ** 1.6 * long,
  }))
})

const wave = says('public', 4)
const lookAt = (t, [x, y]) => {
  const from = wave + hypot(x, y) / 2600
  return { lit: 0.05 + 0.4 * ease(t, from, from + 0.6), gain: 0.5 }
}

const fromAfar = { lit: 0.09, gain: 2.4 }

const build = (brush, { at, half, high, seed }, up, look, x = 0, bare = 0.34) => {
  const z = high / 2 * up
  if (abs(z) < 0.05) return
  brush.house(inTown(at[0] + x, at[1], z), [half[0], half[1], abs(z)], {
    tone: scale(night.zone, bare * mix(0.4, 1, ease(abs(z), 0, 5))), line: 5, columns: floor(half[0] / 6), deep: floor(half[1] / 6), rows: floor(high / 13), seed, edge: 0.35, ...look,
  })
}

export const drawSquare = (t, brush, x = 0, side = 1) => {
  const up = stand(t) * side, bare = mix(0.34, 1.3, 1 - crowded(t))
  around.forEach(house => build(brush, house, up, lookAt(t, house.at), x, bare))
  Object.values(landmarks).forEach(house => build(brush, house, up, {}, x, bare))
}

const shine = (t, pane) => ease(t, pane.at, pane.at + 0.12) * ease(stand(t), 0.7, 1)
const same = says('twins', 2) + 0.15
export const drawPanes = (t, brush, x = 0) => panes.forEach(pane => {
  const on = shine(t, pane), gain = pane.gain * (1 + 1.6 * pulse(t, same, 0.12, 1.1))
  if (on) brush.plate(inTown(pane.x + x, pane.y, pane.z), [pane.w, 0, 0], [0, 0, pane.h], { corner: 0.6, fill: scale(pane.tone, gain), fade: on })
})

const wet = [[0, 0.42], [-22, 0.22], [-70, 0.08], [-170, 0]]
const drawMirror = (t, brush) => {
  const columns = new Map()
  for (const pane of panes) {
    const id = `${pane.x} ${pane.y}`, column = columns.get(id) ?? { ...pane, light: 0 }
    column.light += shine(t, pane) * pane.gain * pane.h
    columns.set(id, column)
  }
  for (const { x, y, w, tone, light } of columns.values()) {
    const color = scale(tone, min(light, 130) * 0.0042), side = [1, 0, 0]
    const at = z => inTown(x, y, z), faint = fade => [...color, fade]
    if (light) for (let i = 1; i < wet.length; i++) brush.ribbon(at(wet[i - 1][0]), at(wet[i][0]), side, side, faint(wet[i - 1][1]), faint(wet[i][1]), { half: w * 1.72 })
  }
}

const near = (list, camera, far) => {
  const [ox, oy] = inTown(0, 0), x = camera.eye[0] - ox, y = camera.eye[1] - oy
  return list.map(house => ({ house, d: hypot(house.at[0] - x, house.at[1] - y) })).filter(({ d }) => d < far).sort((a, b) => a.d - b.d).map(({ house }) => house)
}

const glow = [0.008, 0.014, 0.028]
const drawGlow = (brush, fade) => {
  const side = [1, 0, 0], far = 3200
  brush.ribbon(inTown(0, far, 0), inTown(0, far, 1100), side, side, [...glow, fade], [...scale(glow, 0.5), 0], { half: 7000 })
  brush.ribbon(inTown(0, far, 1), inTown(0, 600, 1), side, side, [...glow, fade], [...glow, 0], { half: 7000 })
}

const shown = (t, camera) => camera.eye[2] > 0 || t > alone[1]
const lowness = (t, camera) => t < 97.5 ? 1 - ease(camera.eye[2], 220, 900) : 0

const drawMirrored = (t, brush, camera, low) => {
  near(others, camera, 900).forEach(house => build(brush, house, -low * stand(t) * crowded(t), lookAt(t, house.at)))
  drawSquare(t, brush, 0, -low)
}

export const drawCity = (t, brush, camera) => {
  const up = stand(t), crowd = crowded(t)
  if (!up) return
  const above = camera.eye[2] > 0, low = above ? lowness(t, camera) : 0
  if (low) drawMirrored(t, brush, camera, low)
  if (above && crowd) near(others, camera, 9000).forEach(house => build(brush, house, up * crowd, t < back[0] ? lookAt(t, house.at) : fromAfar))
  if (shown(t, camera)) drawSquare(t, brush)
  brush.plate([...yard.at, 0.5], [yard.half[0], 0, 0], [0, yard.half[1], 0], { fill: scale(night.ground, above ? 0.6 : 0.3), fade: mix(1, above ? 0.75 : 1, up) * crowd })
  if (low) drawGlow(brush, up * low)
  if (low) drawMirror(t, brush)
}

export const drawFacts = (t, brush, camera) => {
  if (!stand(t) || !shown(t, camera)) return
  drawPanes(t, brush)
  facts.forEach(({ at, half, high, text, from, tone }, k) => {
    const away = min(from + 1.9, wave + 0.2), fade = ease(t, from, from + 0.3) * (1 - ease(t, away, away + 0.4))
    brush.write(text, inTown(at[0], at[1] - half[1], high + 16), { size: 44, right: [1, 0, 0], up: [0, 0, 1], align: 0.5, face: 'heavy', tone: scale(k === 1 ? night.ink : tone, 1.5), fade })
  })
}
