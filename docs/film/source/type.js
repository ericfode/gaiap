import { ceil } from './math.js'

const em = 180
const pad = 14
const tall = em * 1.34
const base = em * 0.98
const wide = 4096
const digit = 0.616

const letters = [...' !&\'(),-./0123456789:;?ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz+\u2212']
const faces = {
  plain: { weight: 600, letters },
  bold: { weight: 700, letters },
  heavy: { weight: 800, letters },
  dashed: { weight: 800, letters: [...',.0123456789'], dashed: true },
}
const eye = 'M12 4.6c4.9 0 8.6 3.5 10.4 7.4-1.8 3.9-5.5 7.4-10.4 7.4S3.4 15.9 1.6 12C3.4 8.1 7.1 4.6 12 4.6Zm0 3a4.4 4.4 0 1 0 0 8.8 4.4 4.4 0 0 0 0-8.8Zm0 2.3a2.1 2.1 0 1 1 0 4.2 2.1 2.1 0 0 1 0-4.2Z'

const fontOf = face => `${faces[face].weight} ${em}px Overpass`
const boxOf = ([x, y], w, h) => [x / wide, y / wide, (x + w) / wide, (y + h) / wide]

const load = async source => {
  const overpass = new FontFace('Overpass', `url(${source})`, { weight: '100 900' })
  document.fonts.add(await overpass.load())
}

const makeSheet = () => {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = wide
  const ctx = canvas.getContext('2d', { willReadFrequently: true })
  ctx.fillRect(0, 0, wide, wide)
  ctx.fillStyle = ctx.strokeStyle = '#fff'
  ctx.lineWidth = em * 0.052
  ctx.setLineDash([em * 0.1, em * 0.065])
  return ctx
}

const makeShelf = () => {
  let x = 0, y = 0
  return room => {
    if (x + room > wide) {
      x = 0
      y += ceil(tall) + 2
    }
    x += room
    return [x - room, y]
  }
}

const cutFace = (ctx, shelf, name) => {
  ctx.font = fontOf(name)
  return Object.fromEntries(faces[name].letters.map(letter => {
    const advance = ctx.measureText(letter).width, room = ceil(advance + pad * 2), corner = shelf(room)
    ctx[faces[name].dashed ? 'strokeText' : 'fillText'](letter, corner[0] + pad, corner[1] + base)
    return [letter, { box: boxOf(corner, room, tall), room: room / em, advance: advance / em }]
  }))
}

const cutEye = (ctx, shelf) => {
  const corner = shelf(em)
  ctx.translate(corner[0] + pad, corner[1] + pad)
  ctx.scale((em - pad * 2) / 24, (em - pad * 2) / 24)
  ctx.fill(new Path2D(eye), 'evenodd')
  return boxOf(corner, em, em)
}

const kernOf = (ctx, a, b) => (ctx.measureText(a + b).width - ctx.measureText(a).width - ctx.measureText(b).width) / em

const lay = (ctx, cells, face, text, even) => {
  ctx.font = fontOf(face)
  let end = 0
  const spots = [...text].map((letter, i) => {
    const { box, room, advance } = cells[face][letter], fixed = even && letter >= '0' && letter <= '9'
    const kern = i && !fixed ? kernOf(ctx, text[i - 1], letter) : 0, step = fixed ? digit : advance
    end += step + kern
    return { box, room, x: end - (step + advance) / 2 - pad / em }
  })
  return { spots, width: end }
}

export const makeType = async source => {
  await load(source)
  const ctx = makeSheet(), shelf = makeShelf(), laid = new Map()
  const cells = Object.fromEntries(Object.keys(faces).map(name => [name, cutFace(ctx, shelf, name)]))
  return {
    canvas: ctx.canvas,
    eye: cutEye(ctx, shelf),
    rise: base / em,
    tall: tall / em,
    line(text, face = 'bold', even = false) {
      const id = `${face}${even}${text}`
      if (!laid.has(id)) laid.set(id, lay(ctx, cells, face, text, even))
      return laid.get(id)
    },
  }
}
