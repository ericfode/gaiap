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
  heavy: { weight: 800, letters: [...letters, '='] },
}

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
  ctx.fillStyle = '#fff'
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
    ctx.fillText(letter, corner[0] + pad, corner[1] + base)
    return [letter, { box: boxOf(corner, room, tall), room: room / em, advance: advance / em }]
  }))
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
    rise: base / em,
    tall: tall / em,
    line(text, face = 'bold', even = false) {
      const id = `${face}${even}${text}`
      if (!laid.has(id)) laid.set(id, lay(ctx, cells, face, text, even))
      return laid.get(id)
    },
  }
}
